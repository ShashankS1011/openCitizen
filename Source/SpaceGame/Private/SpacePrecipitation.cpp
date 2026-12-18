#include "SpaceGameMode.h"

#include "Engine/World.h"
#include "Components/DecalComponent.h"
#include "Engine/Texture2D.h"
#include "RHITypes.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "PlanetPrecipitation.h"
#include "PlanetUnreal.h"
#include "ProceduralMeshComponent.h"
#include "SpaceCharacter.h"
#include "SpaceGroundPressure.h"
#include "SpaceOptions.h"
#include "SpaceShip.h"

namespace
{
	TAutoConsoleVariable<float> LocalFallGain(TEXT("space.Precipitation"), 1.f,
		TEXT("Local rain and snow visibility. Zero disables the particle draw, wetting and mist are independent."));

	template<typename T>
	T* LoadWeatherAsset(const TCHAR* Name)
	{
		const FString Path = FString(TEXT("/Game/Planet/Weather/")) + Name;
		return FPackageName::DoesPackageExist(Path) ? LoadObject<T>(nullptr, *(Path + TEXT(".") + Name)) : nullptr;
	}
}

// All particles, including splashes, share one local-space mesh and draw.
// The camera translates through the field. Turning never rotates the field.
struct FSpacePrecipitation
{
	using FParticle = planet::precipitation::Particle;
	static constexpr int32 Quads = 1152;
	static constexpr int32 Columns = 23;
	static constexpr int32 Centre = Columns / 2;
	static constexpr double Step = 1.48;
	struct FColumn
	{
		FIntPoint Cell = FIntPoint(MAX_int32, MAX_int32);
		double Expiry = 0.;
		double Top = -400.;
		FVector Normal = FVector::ZeroVector;
		double Pulse = 0.;
		bool bHard = false;
	};
	FColumn Cache[Columns * Columns];
	TWeakObjectPtr<const APlanetActor> LastBody;
	TWeakObjectPtr<UProceduralMeshComponent> Mesh;
	TWeakObjectPtr<UMaterialParameterCollection> Collection;
	TArray<FParticle> Particles;
	TArray<FVector> Points;
	TArray<FVector2D> UV, Payload;
	planet::precipitation::SurfaceWater Ground;
	FSpaceGroundPressure Stems;
	FLinearColor LastWater = FLinearColor::Black;
	planet::Weather Air;
	FVector LastEye = FVector::ZeroVector;
	FVector Origin = FVector::ZeroVector;
	FVector Up = FVector::UpVector, East = FVector::RightVector, North = FVector::ForwardVector;
	FVector View = FVector::ForwardVector;
	planet::Vec3d EyeM;
	double Time = 0.;
	double Speed = 0.;
	double GridAge = 0.;
	double Floor = -400.;
	int32 Used = 0, Rendered = 0, Blocked = 0, Splashes = 0, Queries = 0;
	int32 LastUsed = 0;
	bool bHasGrid = false, bActive = false, bMissing = false, bSheltered = false, bRoof = false;

	planet::Vec3d ToLocal(const FVector& V) const
	{
		return {V.Dot(East), V.Dot(North), V.Dot(Up)};
	}

	FVector FromLocal(const planet::Vec3d& P) const
	{
		return East * P.x + North * P.y + Up * P.z;
	}

	bool Create(UWorld& World)
	{
		if (Mesh.IsValid()) { return true; }
		if (bMissing) { return false; }
		UMaterialInterface* Look = LoadWeatherAsset<UMaterialInterface>(TEXT("M_Precipitation"));
		if (!Look || !Collection.IsValid())
		{
			UE_LOG(LogTemp, Display, TEXT("[Weather] Local precipitation material is unavailable"));
			bMissing = true;
			return false;
		}
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		AActor* Holder = World.SpawnActor<AActor>(Spawn);
		if (!Holder) { return false; }
		UProceduralMeshComponent* Field = NewObject<UProceduralMeshComponent>(Holder);
		Holder->SetRootComponent(Field);
		Field->SetMobility(EComponentMobility::Movable);
		Field->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Field->SetGenerateOverlapEvents(false);
		Field->SetCanEverAffectNavigation(false);
		Field->SetCastShadow(false);
		Field->bAffectDynamicIndirectLighting = false;
		Field->bAffectDistanceFieldLighting = false;
		Field->SetMaterial(0, Look);
		Field->SetVisibility(false);
		Field->RegisterComponent();
		Mesh = Field;
		Points.SetNumZeroed(4*Quads);
		Payload.SetNumZeroed(4*Quads);
		UV.Reset(4*Quads);
		TArray<int32> Indices;
		Indices.Reserve(6*Quads);
		for (int32 I = 0; I < Quads; ++I)
		{
			const int32 A = I * 4;
			Indices.Append({A, A+1, A+2, A, A+2, A+3});
			UV.Append({FVector2D(0.,0.), FVector2D(1.,0.), FVector2D(1.,1.), FVector2D(0.,1.)});
		}
		Field->CreateMeshSection(0, Points, Indices, {}, UV, Payload, {}, {}, {}, {}, false);
		Particles.Reset(3050);
		for (uint32 I = 0; I < 3050; ++I) { Particles.Emplace(I); }
		return true;
	}

	void Quad(const FVector& At, const FVector& Across, const FVector& Along, double Style, double Opacity)
	{
		if (Used == Quads || Opacity < .007) { return; }
		const int32 I = 4 * Used++;
		Points[I] = (At - Across - Along) * 100.;
		Points[I+1] = (At + Across - Along) * 100.;
		Points[I+2] = (At + Across + Along) * 100.;
		Points[I+3] = (At - Across + Along) * 100.;
		for (int32 J = I; J < I+4; ++J) { Payload[J] = FVector2D(Style, FMath::Min(1., Opacity)); }
	}

	FColumn& Column(const FIntPoint& Cell)
	{
		const int32 X = (Cell.X % Columns + Columns) % Columns;
		const int32 Y = (Cell.Y % Columns + Columns) % Columns;
		return Cache[Y*Columns + X];
	}

	static FIntPoint CellOf(const planet::Vec3d& P)
	{
		return {FMath::RoundToInt32(P.x / Step), FMath::RoundToInt32(P.y / Step)};
	}

	// Cache cells on the ground, not on the screen. The highest surface
	// intercepts the entire column below it, including decks and arcades.
	void Trace(UWorld& World, const FCollisionQueryParams& Query, const FIntPoint& Cell, FColumn& C)
	{
		const FVector XY = Origin + (East*Cell.X + North*Cell.Y)*(Step*100.);
		FHitResult Hit;
		const double CentreZ = EyeM.z * 100.;
		const bool bHit = World.LineTraceSingleByChannel(Hit, XY + Up*(CentreZ + 9200.),
			XY + Up*(CentreZ - 1800.), ECC_Visibility, Query);
		C.Cell = Cell;
		C.Expiry = Time + .68 + .23*planet::precipitation::unit(GetTypeHash(Cell));
		C.Top = bHit ? Up.Dot(Hit.ImpactPoint - Origin)*.01 : -400.;
		C.Normal = bHit ? Hit.ImpactNormal : FVector::ZeroVector;
		const AActor* Support = Hit.GetActor();
		C.bHard = Support && C.Normal.Dot(Up) > .38 && !Support->IsA<APlanetActor>() && !Support->IsA<APawn>();
		C.Pulse = planet::precipitation::unit(GetTypeHash(Cell) ^ 0x1ee293u);
		++Queries;
	}

	void Cover(UWorld& World, const APlanetActor& Body, const FVector& Eye, const AActor* Ignore, bool bReset, double Dt)
	{
		GridAge += Dt;
		if (bReset || GridAge > .16)
		{
			Floor = Up.Dot(Body.GroundUnder(Eye) - Origin)*.01;
			GridAge = 0.;
		}
		if (EyeM.z - Floor > 145. || Speed > 65.) { return; }
		FCollisionQueryParams Query(FName(TEXT("WeatherRoof")), true);
		if (Ignore) { Query.AddIgnoredActor(Ignore); }
		const FIntPoint At = CellOf(EyeM);
		const int32 Budget = bReset ? 65 : 18;
		// Visit closest cells first. Stagger expiry so still shots don't
		// continuously issue hundreds of traces or rebuild every tick.
		for (int32 D = 0; D <= Centre && Queries < Budget; ++D)
		{
			for (int32 X = -D; X <= D && Queries < Budget; ++X)
			{
				for (int32 Y = -D; Y <= D && Queries < Budget; Y += FMath::Abs(X)==D ? 1 : D*2)
				{
					const FIntPoint Cell(At.X+X, At.Y+Y);
					FColumn& C = Column(Cell);
					if (C.Cell != Cell || C.Expiry <= Time) { Trace(World, Query, Cell, C); }
				}
			}
		}
	}

	#include "SpaceRainSurface.inl"

	void Impact(const FColumn& C, double Brightness)
	{
		// A thin ring only on a traced, upward-facing surface. Vary its
		// centre and period on every impact without advancing a shared RNG.
		if (C.Top < EyeM.z - 9. || C.Top > EyeM.z + 3. || C.Normal.Dot(Up) < .78 ||
			C.Expiry < Time || Used >= Quads) { return; }
		const double Cycle = Time*(1.33 + C.Pulse*1.24) + C.Pulse*2.;
		const double Age = FMath::Frac(Cycle) * 2.64;
		if (Age >= 1.) { return; }
		const uint32 Seed = GetTypeHash(C.Cell) ^ (static_cast<uint32>(Cycle)*0x7535a73u);
		FVector A, B;
		C.Normal.FindBestAxisVectors(A, B);
		const FVector Contact = FromLocal(planet::Vec3d(C.Cell.X*Step, C.Cell.Y*Step, C.Top) - EyeM)
			+ C.Normal*.011 + A*(planet::precipitation::unit(Seed)-.5) + B*(planet::precipitation::unit(Seed+1)-.5);
		if (Contact.SizeSquared() > 81. || View.Dot(Contact) < 0.) { return; }
		const double R = .012 + .096*Age;
		const int32 Before = Used;
		Quad(Contact, A*R, B*R, 2., (.56 - .53*Age)*Brightness);
		Splashes += Used - Before;
	}

	void Draw(const FParticle& P, const FVector& MoveMps, const FVector& Wind, double Gain)
	{
		const double Weight = P.opacity(Air.shower, Air.snowFraction);
		if (Weight < .015 || Used >= Quads) { return; }
		const FVector At = FromLocal(P.position);
		if (At.Dot(View) < -.18) { return; }
		const double Range = At.Size();
		const bool bSnow = P.snow(Air.snowFraction);
		const double Shell = bSheltered ? FMath::SmoothStep(3.7, 6.6, Range) : 1.;
		const auto Loc = P.position + EyeM;
		const FIntPoint Cell = CellOf(Loc);
		const FColumn& C = Column(Cell);
		const bool bSampled = C.Cell == Cell && C.Expiry + .33 > Time;
		const double Top = bSampled && C.Top > -399. ? C.Top : Floor;
		const double Gap = Loc.z - Top;
		if (Shell <= .01 || Gap < .025 || (!bSampled && bSheltered && Speed < 12.))
		{
			++Blocked;
			return;
		}
		const double Soft = FMath::SmoothStep(.025, .31, Gap) * Shell * Gain;
		const FVector Sight = At / Range;
		// Wind-projected rain needs a shorter shutter and lower per-pixel
		// energy for long trails. Keep the slow tumbling flakes unchanged.
		const double Exposure = bSnow ? .017 : .0114;
		FVector Velocity = FromLocal(P.velocity) - MoveMps;
		Velocity -= Sight * Sight.Dot(Velocity);
		const double Streak = Velocity.Size() * .5 * Exposure;
		const double AngularWidth = (bSnow ? .00084 : .00068) * Range;
		const double Width = P.scale * (bSnow ? .0105 : .0023) + AngularWidth;
		const double Trail = FMath::Clamp(Streak, Width, bSnow ? .32 : .67);
		const FVector Axis = Streak > .0001 ? Velocity.GetSafeNormal() : Wind;
		FVector Across = Sight.Cross(Axis).GetSafeNormal();
		if (Across.IsNearlyZero()) { Across = FVector::ForwardVector; }
		const FVector Along = Across.Cross(Sight);
		const double Glint = bSnow ? .76 + .22*FMath::Sin(Time*6.7 + P.phase)
			: (.69 + .26*FMath::Sin(Time*4.34 + P.phase)) * (.64 + .36/(1. + 7.*Trail));
		const double Sharp = bSnow ? (.47 + .14*P.speed) : (.155 + .115*P.speed);
		const double Fade = Sharp * Glint * Weight * Soft * FMath::Clamp(1.42 - .047*Range, .43, 1.);
		Quad(At, Across*Width, Along*Trail, bSnow ? 1. : 0., Fade);
	}

	void Wet(UWorld& World, double Day, double Dt, bool bReset)
	{
		Ground.advance(Air, Day, Dt, bReset);
		if (bMissing) { return; }
		if (!Collection.IsValid() && Ground.film + Ground.frost > .002)
		{
			Collection = LoadWeatherAsset<UMaterialParameterCollection>(TEXT("MPC_Precipitation"));
			if (!Collection.IsValid())
			{
				bMissing = true;
				UE_LOG(LogTemp, Display, TEXT("[Weather] Surface water assets absent"));
			}
		}
		if (Collection.IsValid())
		{
			const FLinearColor Water(static_cast<float>(Ground.film), static_cast<float>(Ground.frost),
				static_cast<float>(Day), static_cast<float>(Air.shower));
			if (!LastWater.Equals(Water, .004f) || bReset || (Ground.film + Ground.frost < .002 && LastWater.R + LastWater.G > .002f))
			{
				if (auto* Values = World.GetParameterCollectionInstance(Collection.Get()))
				{
					Values->SetVectorParameterValue(TEXT("SurfaceWater"), Water);
					LastWater = Water;
				}
			}
		}
	}

	void Frame(UWorld& World, const APlanetActor* Body, const FVector& Eye, const FVector& Ahead,
		const FVector& ToSun, const AActor* Ignore, bool bCabin, bool bWeather, double Dt)
	{
		const FVector Delta = (Eye - LastEye) * .01;
		const bool bArrival = Body != LastBody.Get() || Delta.SizeSquared() > 3600.;
		const FVector Vertical = Body ? Body->UpAt(Eye) : Up;
		const double Sunlight = Vertical.Dot(ToSun);
		const double Day = FMath::SmoothStep(-.092, .38, Sunlight) * (.56 + .44*FMath::Clamp(Sunlight, 0., 1.));
		Air = bWeather && Body ? Body->WeatherAt(Eye) : planet::Weather{};
		Wet(World, Day, Dt, bArrival);
		LastBody = Body;
		LastEye = Eye;
		Time += Dt;
		Used = Rendered = Splashes = Blocked = Queries = 0;
		bRoof = false;
		bSheltered = false;
		Speed = bArrival || Dt < .0001 ? 0. : Delta.Size() / Dt;
		const double Gain = FMath::Clamp(static_cast<double>(LocalFallGain.GetValueOnGameThread()), .0, 2.)
			* (1.-FMath::SmoothStep(75., 185., Speed));
		const bool bFalling = Air.shower >= .006 && Gain >= .008;
		if (!Body || (!bFalling && Ground.film + Ground.frost < .025) || Speed > 185. || !Create(World))
		{
			if (bActive && Mesh.IsValid()) { Mesh->SetVisibility(false); }
			bActive = bHasGrid = false;
			EndSurvey();
			return;
		}

		bSheltered = bCabin;
		View = Ahead;
		const bool bReset = !bHasGrid || bArrival || Delta.SizeSquared() > 144. ||
			(Eye-Origin).SizeSquared() > FMath::Square(41000.) || Vertical.Dot(Up) < .999995;
		if (bReset)
		{
			Up = Vertical;
			Up.FindBestAxisVectors(East, North);
			Origin = Eye;
			for (auto& C : Cache) { C = FColumn{}; }
		}
		EyeM = ToLocal(Eye - Origin)*.01;
		Cover(World, *Body, Eye, Ignore, bReset, Dt);
		bHasGrid = true;
		UpdateSurvey(bReset);
		if (!bFalling)
		{
			if (bActive) { Mesh->SetVisibility(false); }
			bActive = false;
			return;
		}
		const auto& Overhead = Column(CellOf(EyeM));
		bRoof = Overhead.Cell == CellOf(EyeM) && Overhead.Top > EyeM.z + .06;
		const auto Shift = bReset ? planet::Vec3d{} : ToLocal(Delta);
		const auto Wind = ToLocal(PlanetUnreal::Direction(Air.windMps));
		const FVector MoveMps = bReset || Dt < .0001 ? FVector::ZeroVector : Delta / Dt;

		const int32 Detail = FSpaceOptions::Get().Detail;
		const int32 N = Detail >= 2 ? Particles.Num() : (Detail == 0 ? 1220 : 2080);
		for (int32 I = 0; I < N; ++I)
		{
			FParticle& P = Particles[I];
			P.advance(Shift, Wind, Time, Dt, Air.snowFraction);
			Draw(P, MoveMps, East, Gain);
		}
		Rendered = Used;
		const double Rain = Air.shower * (1. - Air.snowFraction) * Gain;
		if (Rain > .18 && Detail > 0 && Speed < 10. && !bSheltered)
		{
			for (const auto& C : Cache) { Impact(C, Rain); }
		}
		for (int32 I = 4*Used; I < 4*LastUsed; ++I) { Points[I] = FVector::ZeroVector; }
		LastUsed = Used;
		Mesh->SetWorldLocation(Eye);
		Mesh->UpdateMeshSection(0, Points, {}, UV, Payload, {}, {}, {}, {});
		if (!bActive) { Mesh->SetVisibility(true); }
		bActive = true;
	}
};

double ASpaceGameMode::UpdatePrecipitation(const APlanetActor* Body, const FVector& ViewCm, const FVector& ToSun, const double Dt)
{
	if (!Precipitation) { Precipitation = MakeShared<FSpacePrecipitation>(); }
	const auto* PC = GetWorld()->GetFirstPlayerController();
	FVector Eye = ViewCm;
	FRotator Rotation = FRotator::ZeroRotator;
	if (PC)
	{
		PC->GetPlayerViewPoint(Eye, Rotation);
		if (FVector::DistSquared(Eye, ViewCm) > FMath::Square(40000.)) { Eye = ViewCm; }
	}
	const bool bOnShip = Ship && Ship->HasPilot();
	const bool bCabin = bOnShip ? !Ship->IsThirdPersonCamera() : Walker && Walker->IsAboard();
	Precipitation->Stems.Update(*GetWorld(), Body, Walker.Get(), Ship.Get(), Eye, FMath::Max(0.,Dt));
	Precipitation->Frame(*GetWorld(), Body, Eye, Rotation.Vector(), ToSun, Walker.Get(), bCabin,
		bCirculation, FMath::Max(0., Dt));
	return Precipitation->Air.shower;
}

int32 ASpaceGameMode::CoverContacts() const
{
	return Precipitation ? Precipitation->Stems.LoadedPads() : 0;
}

double ASpaceGameMode::CoverPressure() const
{
	if (!Precipitation || !Precipitation->Stems.Published()) { return 0.; }
	return Precipitation->Stems.Source() * Precipitation->Stems.Strength();
}

FString ASpaceGameMode::DescribePrecipitation() const
{
	if (!Precipitation) { return TEXT("inactive"); }
	const FSpacePrecipitation& P = *Precipitation;
	const float Deck = bCirculation && CloudLook ? CloudLook->K2_GetScalarParameterValue(TEXT("CloudCoverage")) : -1.f;
	return FString::Printf(TEXT("fall=%.3f snow=%.3f film=%.3f frost=%.3f visible=%d blocked=%d rings=%d probes=%d shelter=%d roof=%d speed=%.1f sky=%.3f hard=%d pressure=%d/%.3f writes=%d"),
		P.Air.shower, P.Air.snowFraction, P.Ground.film, P.Ground.frost, P.Rendered, P.Blocked, P.Splashes,
		P.Queries, P.bSheltered, P.bRoof, P.Speed, Deck, P.HardSurfaces, P.Stems.Source(), P.Stems.Strength(), P.Stems.Published());
}

bool ASpaceGameMode::CheckWeatherView(const int32 ViewId) const
{
	if (!Precipitation) { return false; }
	const FSpacePrecipitation& P = *Precipitation;
	if (!Planet || !bCirculation) { return P.Rendered == 0; }
	const auto Climate = Planet->Climate();
	const auto Mode = Climate.pattern;
	// Read back the actual volume material. Particle and wetness checks
	// alone can pass while a fresh game is still rendering the default sky.
	if (!CloudLook || AtmosphereBody.Get() != Planet.Get()) { return false; }
	if (FMath::Abs(CloudLook->K2_GetScalarParameterValue(TEXT("CloudCoverage"))
		- planet::weatherFrame(Climate, 0.).coverage) > .001) { return false; }
	if (FMath::Abs(CloudLook->K2_GetScalarParameterValue(TEXT("CloudRadiusM")) - Climate.radiusM) > .5) { return false; }
	if (ViewId >= 109) { return P.Air.shower == 0. && P.Rendered == 0; }
	if (Mode == planet::WeatherPattern::Clear) { return P.Rendered == 0 && P.Air.shower == 0.; }
	if (Mode != planet::WeatherPattern::Natural && ViewId <= 106)
	{
		const bool bSnow = Mode == planet::WeatherPattern::Snow;
		if (P.Air.shower < .75 || (P.Air.snowFraction > .5) != bSnow) { return false; }
		if (bSnow ? P.Ground.frost < .5 : P.Ground.film < .5) { return false; }
	}
	if (P.Air.shower < .25) { return true; }
	if (LocalFallGain.GetValueOnGameThread() <= 0.f) { return P.Rendered == 0; }
	if (ViewId == 104) { return P.bRoof && P.Blocked > 0; }
	return P.Rendered > 20;
}
