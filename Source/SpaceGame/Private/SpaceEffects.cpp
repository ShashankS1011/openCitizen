#include "SpaceEffects.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

namespace
{
	// (Glows are in nits and far above real ones: the camera is exposed for daylight, in which white paper is some
	// eight thousand.)
	const FLinearColor FlashColour(150000.f, 122000.f, 80000.f);
	const FLinearColor SparkColour(300000.f, 135000.f, 26000.f);
	const FLinearColor RingColour(90000.f, 120000.f, 190000.f);
	// The shapes are the engine's own, a metre across.
	constexpr double ShapeCm = 100.0;
	// How wide, at the least, anything thin is drawn for how far off it is: about a picture element and a half.
	// (Thinner, a shot a kilometre away is a broken line of dots; it is drawn this wide and that much fainter instead.)
	constexpr double LeastWidthPerCm = 0.0015;

	bool PriorRounds() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRounds")); return bPrior; }

	/** How near a streak comes to the eye, and how much of it is left there: what flies past the face is over before it is seen, and was drawn
	 * as a flat glowing oval as thick as a leg. */
	double NearOf(const FVector& Mid, const FVector& Way, const double Long, const FVector& Eye) { return FMath::PointDistToSegment(Eye, Mid-Way*Long*.5, Mid+Way*Long*.5); }
	double LeftNear(const double Near, const double From, const double To) { return FMath::SmoothStep(From, To, Near); }
}

ASpaceEffects::ASpaceEffects()
{
	PrimaryActorTick.bCanEverTick = true;
	// After everything that moves has moved and said what it has to show.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Root);
}

ASpaceEffects* ASpaceEffects::Get(const UObject* Context)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	static TWeakObjectPtr<ASpaceEffects> Last;
	if (Last.IsValid() && Last->GetWorld() == World)
	{
		return Last.Get();
	}
	if (TActorIterator<ASpaceEffects> Each(World); Each)
	{
		Last = *Each;
		return *Each;
	}
	Last = World->SpawnActor<ASpaceEffects>();
	return Last.Get();
}

double ASpaceEffects::Unit()
{
	Dice ^= Dice << 13;
	Dice ^= Dice >> 17;
	Dice ^= Dice << 5;
	return (Dice % 100000u) / 100000.0;
}

FVector ASpaceEffects::AnyWay()
{
	const double Z = Unit() * 2.0 - 1.0;
	const double A = Unit() * UE_TWO_PI;
	const double R = FMath::Sqrt(FMath::Max(1.0 - Z * Z, 0.0));
	return FVector(R * FMath::Cos(A), R * FMath::Sin(A), Z);
}

UInstancedStaticMeshComponent* ASpaceEffects::Shapes(const TCHAR* Name, const TCHAR* Mesh, const TCHAR* Material, const int32 Numbers)
{
	UInstancedStaticMeshComponent* Out = NewObject<UInstancedStaticMeshComponent>(this, Name);
	Out->SetupAttachment(Root);
	Out->SetMobility(EComponentMobility::Movable);
	Out->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
	Out->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Out->SetCastShadow(false);
	Out->SetCanEverAffectNavigation(false);
	Out->bAffectDynamicIndirectLighting = false;
	Out->bAffectDistanceFieldLighting = false;
	Out->bNeverDistanceCull = true;
	Out->SetNumCustomDataFloats(Numbers);
	if (UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, Material))
	{
		Out->SetMaterial(0, Look);
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("Effects: %s is missing; run Tools/ue.py content"), Material);
	}
	Out->RegisterComponent();
	return Out;
}

void ASpaceEffects::Draw(UInstancedStaticMeshComponent* Into, const TArray<FTransform>& Places, const TArray<float>& Numbers, const int32 Each)
{
	if (Into->GetInstanceCount() == 0 && Places.IsEmpty())
	{
		return;
	}
	Into->ClearInstances();
	if (Places.IsEmpty())
	{
		return;
	}
	Into->AddInstances(Places, false, false, false);
	Into->SetCustomData(0, Places.Num() - 1, MakeArrayView(Numbers.GetData(), Places.Num() * Each), false);
	Into->MarkRenderStateDirty();
}

// --- for this frame --------------------------------------------------------------------------

void ASpaceEffects::Bolt(const FVector& AtCm, const FVector& WayCm, const double Scale, const FLinearColor& Colour)
{
	const double Far = FVector::Dist(AtCm, EyeCm);
	const double True = 26.0 * Scale;
	const double Wide = FMath::Max(True, Far * LeastWidthPerCm);
	const float Thin = static_cast<float>(FMath::Clamp(True / Wide, 0.16, 1.0));
	const double Long = FMath::Max(1900.0 * Scale, Wide * 4.0);
	const FQuat Turn = FRotationMatrix::MakeFromX(WayCm.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector)).ToQuat();
	// A hot core, nearly white, in a wider sheath of its colour.
	const float Top = FMath::Max3(Colour.R, Colour.G, Colour.B);
	const FLinearColor Core = FMath::Lerp(Colour, FLinearColor(Top, Top, Top), 0.6f) * Thin;
	FrameGlows.Add({AtCm, Turn, FVector(Long, Wide, Wide), Core, 2.6f});
	FrameGlows.Add({AtCm, Turn, FVector(Long * 1.3, Wide * 3.4, Wide * 3.4), Colour * (0.11f * Thin), 1.4f});
}

void ASpaceEffects::Round(const FVector& AtCm, const FVector& VelocityCm, const double FlownCm, const FLinearColor& Colour)
{
	const FVector Way = VelocityCm.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	// Half of a sixtieth of a second, and never back through the weapon it came from.
	const double Long = FMath::Clamp(FMath::Min(VelocityCm.Size()/120., FlownCm), 12., 460.);
	const FVector Mid = AtCm-Way*(Long*.5);
	const double Near = NearOf(Mid, Way, Long, EyeCm), Left = LeftNear(Near, 150., 340.);
	if (Left <= .01) { return; }
	const double True = 1.3, Wide = FMath::Max(FMath::Min(True, Near*.0045), Near*LeastWidthPerCm);
	const float Thin = static_cast<float>(FMath::Clamp(True/FMath::Max(Wide, True), .16, 1.)*Left), Top = FMath::Max3(Colour.R, Colour.G, Colour.B);
	const FQuat Turn = FRotationMatrix::MakeFromX(Way).ToQuat();
	// The hot thread, and a glow about it that stays under what white paper gives in the sun: brighter, it was seen to its very edge as a solid thing.
	FrameGlows.Add({Mid, Turn, FVector(Long, Wide, Wide), FMath::Lerp(Colour, FLinearColor(Top, Top, Top), .55f)*Thin, 2.2f});
	FrameGlows.Add({Mid, Turn, FVector(Long*1.06, Wide*7., Wide*7.), Colour*(.011f*Thin), 2.6f});
}

void ASpaceEffects::Plume(const FVector& NozzleCm, const FVector& Back, const double RadiusCm, const double Level, const FLinearColor& Colour)
{
	if (Level <= 0.01)
	{
		return;
	}
	const FVector Way = Back.GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector);
	const double Long = RadiusCm * (2.5 + 11.0 * Level);
	// (The cone stands along its own Z, its point up: its mouth is at the nozzle and its point down the wake.)
	FramePlumes.Add({NozzleCm + Way * (Long * 0.5 - RadiusCm * 0.15), FRotationMatrix::MakeFromZ(Way).ToQuat(), FVector(RadiusCm * 1.5, RadiusCm * 1.5, Long), Colour * 0.45f, static_cast<float>(Level)});
	// And the glare at the mouth of it.
	FrameGlows.Add({NozzleCm + Way * RadiusCm * 0.2, FQuat::Identity, FVector(RadiusCm * 2.6), Colour * static_cast<float>(0.16 * Level), 3.0f});
}

bool ASpaceEffects::HasJets()
{
	static const bool bAsked = !FParse::Param(FCommandLine::Get(), TEXT("PriorJets")) && FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Wyvern/Refit/M_WyvernExhaust"));
	return bAsked;
}

void ASpaceEffects::Jet(const FVector& NozzleCm, const FVector& Back, const FVector& Across, const double RadiusCm, const double Aspect, const double Level, const double Boost, const double Air, const double Gain, const int32 Tone, const double Long)
{
	if (Level < 0.022 || Gain <= 0.0) { return; }
	// (As FSpaceWyvernLift::DrawExhaust: a box four radii wide, its first part inside the nozzle; two axes of it for the ray of the eye.)
	const double Sleeve = RadiusCm * 0.9, Travel = RadiusCm * Long * (1.8 + 7.6 * Level + 2.0 * Boost + (1.0 - Air) * 1.5 * Level), Size = Travel + Sleeve;
	const FVector Way = Back.GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector);
	FFrameJet Out;
	Out.Turn = FRotationMatrix::MakeFromZX(Way, Across).ToQuat();
	Out.AtCm = NozzleCm + Way * ((Travel - Sleeve) * 0.5);
	Out.SizeCm = FVector(RadiusCm * 4.0, RadiusCm * 4.0 / Aspect, Size);
	const FVector X = Out.Turn.GetAxisX(), Z = Out.Turn.GetAxisZ();
	const double Numbers[18] = {X.X, X.Y, X.Z, Z.X, Z.Y, Z.Z, Aspect, RadiusCm / Size, 2100.0 / RadiusCm, Level * Gain, Boost, FMath::Clamp(Air, 0.0, 1.0),
		0.113 + 0.192 * FrameJets.Num(), 0.0, Sleeve / Size, 0.0, Level, double(Tone)};      // (what she burns, whatever the eye makes of it: the shape goes by that; then the tone of her fire)
	for (int32 I = 0; I < 18; ++I) { Out.Numbers[I] = static_cast<float>(Numbers[I]); }
	FrameJets.Add(Out);
}

void ASpaceEffects::HotAir(const FVector& NozzleCm, const FVector& Back, const FVector& Across, const double RadiusCm, const double Level, const double Air)
{
	if (!AirShapes || Level < 0.05 || Air < 0.02) { return; }
	const double Wide = RadiusCm * 5.0, Long = RadiusCm * (14.0 + 16.0 * Level);
	const FVector Way = Back.GetSafeNormal(UE_SMALL_NUMBER, -FVector::ForwardVector);
	FFrameAir Out;
	Out.Turn = FRotationMatrix::MakeFromZX(Way, Across).ToQuat();
	Out.AtCm = NozzleCm + Way * (Long * 0.5);
	Out.SizeCm = FVector(Wide, Wide, Long);
	// (A twentieth of the nozzle's radius at most, whatever the distance: as an angle, in shares of the picture.)
	const double Much = FMath::Min(0.05 * RadiusCm / FMath::Max(FVector::Dist(NozzleCm, EyeCm), 1.0), 0.006) * FMath::Clamp(0.4 + Level, 0.0, 1.0) * FMath::Clamp(Air * 1.5, 0.0, 1.0);
	const FVector X = Out.Turn.GetAxisX(), Z = Out.Turn.GetAxisZ();
	const double Numbers[9] = {X.X, X.Y, X.Z, Z.X, Z.Y, Z.Z, Wide / Long, Much, 0.17 + 0.23 * FrameAirs.Num()};
	for (int32 I = 0; I < 9; ++I) { Out.Numbers[I] = static_cast<float>(Numbers[I]); }
	FrameAirs.Add(Out);
}

void ASpaceEffects::Beam(const FVector& FromCm, const FVector& ToCm, const double WidthCm, const FLinearColor& Colour)
{
	const FVector Along = ToCm - FromCm;
	const double Long = Along.Size();
	if (Long < 1.0)
	{
		return;
	}
	const FQuat Turn = FRotationMatrix::MakeFromX(Along / Long).ToQuat();
	const FVector Mid = (FromCm + ToCm) * 0.5;
	const double Wide = FMath::Max(WidthCm, FVector::Dist(Mid, EyeCm) * LeastWidthPerCm);
	const float Top = FMath::Max3(Colour.R, Colour.G, Colour.B);
	// (Drawn half again as long as it is, so the ends of the spindle fall beyond where it starts and stops.)
	FrameGlows.Add({Mid, Turn, FVector(Long * 1.5, Wide, Wide), FMath::Lerp(Colour, FLinearColor(Top, Top, Top), 0.5f), 2.4f});
	FrameGlows.Add({Mid, Turn, FVector(Long * 1.5, Wide * 4.0, Wide * 4.0), Colour * 0.12f, 1.4f});
	FrameGlows.Add({ToCm, FQuat::Identity, FVector(Wide * 7.0), Colour * 0.8f, 2.0f});
}

void ASpaceEffects::Glint(const FVector& AtCm, const double SizeCm, const FLinearColor& Colour, const double Power)
{
	const double Wide = FMath::Max(SizeCm, FVector::Dist(AtCm, EyeCm) * LeastWidthPerCm * 1.5);
	const float Thin = static_cast<float>(FMath::Clamp(FMath::Square(SizeCm / Wide), 0.04, 1.0));
	FrameGlows.Add({AtCm, FQuat::Identity, FVector(Wide), Colour * Thin, static_cast<float>(Power)});
}

// --- lasting ---------------------------------------------------------------------------------

void ASpaceEffects::Flash(const FVector& AtCm, const double SizeCm, const FLinearColor& Colour, const double Seconds, const FVector& DriftCm)
{
	FGlow Out;
	Out.AtCm = AtCm;
	Out.VelocityCm = DriftCm;
	Out.Life = FMath::Max(Seconds, 0.02);
	Out.SizeFrom = SizeCm * 0.6;
	Out.SizeTo = SizeCm;
	Out.Colour = Colour;
	Out.Power = 3.2f;
	Out.FadePower = 1.4f;
	Glows.Add(Out);
}

void ASpaceEffects::Muzzle(const FVector& AtCm, const FVector& WayCm, const FLinearColor& Colour, const FVector& DriftCm)
{
	const FVector Way = WayCm.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Side = (Way^(FMath::Abs(Way.Z) < .9 ? FVector::UpVector : FVector::ForwardVector)).GetSafeNormal();
	const float Top = FMath::Max3(Colour.R, Colour.G, Colour.B);
	const FLinearColor Hot = FMath::Lerp(Colour, FLinearColor(Top, Top, Top), .5f);
	const auto Tongue = [&](const FVector& Dir, const double Long, const double Wide, const float Bright)
	{
		FGlow Out;
		Out.AtCm = AtCm+Dir*(Long*.5);
		Out.VelocityCm = DriftCm;
		Out.Life = .045;
		Out.SizeFrom = Wide;
		Out.SizeTo = Wide*.6;
		Out.Stretch = Long;
		Out.Streak = Dir;
		Out.Colour = Hot*Bright;
		Out.Power = 2.4f;
		Out.FadePower = 1.2f;
		Glows.Add(Out);
	};
	Tongue(Way, 17.+13.*Unit(), 4.2, .55f);
	const int32 Count = 3+static_cast<int32>(Unit()*2.99);
	const double Roll = Unit()*UE_TWO_PI;
	for (int32 I = 0; I < Count; ++I)
	{
		const double About = Roll+UE_TWO_PI*(I+.5*Unit())/Count, Off = .85+.45*Unit();
		const FVector Out = Side*FMath::Cos(About)+(Way^Side)*FMath::Sin(About);
		Tongue((Way*FMath::Cos(Off)+Out*FMath::Sin(Off)).GetSafeNormal(), 6.+8.*Unit(), 1.8, .30f);
	}
	// (The light about it stays faint: any brighter and it was seen to its edge, a pale balloon on the end of the barrel.)
	FGlow Haze;
	Haze.AtCm = AtCm+Way*5.;
	Haze.VelocityCm = DriftCm;
	Haze.Life = .05;
	Haze.SizeFrom = 15.;
	Haze.SizeTo = 24.;
	Haze.Colour = Colour*.010f;
	Haze.Power = 3.f;
	Haze.FadePower = 1.2f;
	Glows.Add(Haze);
}

void ASpaceEffects::Sparks(const FVector& AtCm, const FVector& Way, const int32 Count, const double SpeedCm, const FVector& DriftCm, const double Scale)
{
	const bool bEveryWay = Way.IsNearlyZero();
	for (int32 Index = 0; Index < Count && Glows.Num() < 1400; ++Index)
	{
		const FVector Dir = bEveryWay ? AnyWay() : (Way.GetSafeNormal() + AnyWay() * 0.7).GetSafeNormal();
		const double Fast = SpeedCm * (0.25 + 1.1 * Unit() * Unit() + 0.3 * Unit());
		FGlow Out;
		Out.AtCm = AtCm;
		Out.VelocityCm = DriftCm + Dir * Fast;
		Out.Life = (0.3 + 0.9 * Unit()) * FMath::Sqrt(Scale);
		Out.SizeFrom = 7.0 * Scale;
		Out.SizeTo = 4.0 * Scale;
		// (Drawn out along its flight by how far it goes in a twenty-fifth of a second: a streak, as the eye has it.)
		Out.Stretch = Fast * 0.04;
		Out.Streak = Dir;
		Out.Colour = SparkColour * static_cast<float>(0.45 + 0.9 * Unit());
		Out.Power = 2.f;
		Out.FadePower = 1.6f;
		Glows.Add(Out);
	}
}

void ASpaceEffects::Burst(const FVector& AtCm, const double Size, const FVector& DriftCm)
{
	++BurstsSetOff;
	const double S = FMath::Clamp(Size, 0.05, 60.0);
	// The flash: the first instant, white.
	Flash(AtCm, 260.0 * FMath::Pow(S, 0.85), FlashColour * static_cast<float>(FMath::Clamp(0.5 + 0.1 * S, 0.5, 1.6)), FMath::Min(0.06 + 0.012 * S, 0.3), DriftCm);
	// The fire: one ball of it for a shot landing, several heaped together for anything bigger.
	const int32 Balls = FMath::Clamp(FMath::RoundToInt32(0.6 + S * 0.45), 1, 9);
	for (int32 Index = 0; Index < Balls && Fires.Num() < 500; ++Index)
	{
		const FVector Off = Index == 0 ? FVector::ZeroVector : AnyWay() * (0.25 + 0.75 * Unit());
		FFire Out;
		Out.AtCm = AtCm + Off * 55.0 * S;
		Out.VelocityCm = DriftCm + Off * 30.0 * S;
		Out.Turn = FRotationMatrix::MakeFromX(AnyWay()).ToQuat();
		Out.Life = FMath::Min((0.34 + 0.1 * S) * (0.8 + 0.4 * Unit()) * (Index == 0 ? 1.0 : 0.85), 4.0);
		Out.SizeTo = (150.0 + 60.0 * Unit()) * S * (Index == 0 ? 1.15 : 0.8);
		Out.SizeFrom = Out.SizeTo * 0.28;
		Out.Seed = static_cast<float>(Unit());
		Out.Bright = S < 2.0 ? 20000.f : 26000.f;
		if (Index == 0)
		{
			// (And it lights what is near it.)
			Out.Lumens = 2500000.0 * FMath::Min(S, 14.0);
			Out.ReachCm = FMath::Min(5000.0 + 1800.0 * S, 45000.0);
		}
		Fires.Add(Out);
	}
	// Sparks and hot fragments, thrown every way.
	Sparks(AtCm, FVector::ZeroVector, FMath::Clamp(FMath::RoundToInt32(3.0 + 2.2 * S), 4, 70), 900.0 + 520.0 * FMath::Sqrt(S), DriftCm, S < .2 && !PriorRounds() ? .2 : FMath::Clamp(0.5 + 0.12 * S, 0.5, 3.2));
	// A great blast throws a ring of its own light across the sky.
	if (S >= 8.0)
	{
		FRing Out;
		Out.AtCm = AtCm;
		Out.VelocityCm = DriftCm;
		Out.Turn = FRotationMatrix::MakeFromZ(AnyWay()).ToQuat();
		Out.Life = 0.55 + 0.035 * S;
		Out.Size = 1500.0 * S;
		Out.Colour = RingColour * static_cast<float>(FMath::Clamp(S / 14.0, 0.6, 2.0));
		Rings.Add(Out);
	}
}

void ASpaceEffects::ShieldFlare(AActor* Round, const FVector& MiddleCm, const FVector& HalfCm, const FVector& HitCm, const double Strength, const FLinearColor& Colour)
{
	if (!Round || Flares.Num() > 160)
	{
		return;
	}
	// (A ship under many guns at once shows the latest few strikes, not a shell alight all over.)
	int32 Fresh = 0;
	for (const FFlare& Each : Flares)
	{
		Fresh += Each.Round == Round && Each.Age < 0.25 ? 1 : 0;
	}
	if (Fresh >= 3)
	{
		return;
	}
	const FVector Local = Round->GetActorTransform().InverseTransformPositionNoScale(HitCm) - MiddleCm;
	FFlare Out;
	Out.Round = Round;
	Out.MiddleCm = MiddleCm;
	// (The shell stands a little off the hull all round.)
	Out.HalfCm = HalfCm * 1.18 + FVector(60.0);
	Out.Hit = (Local / Out.HalfCm).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	Out.Strength = static_cast<float>(FMath::Clamp(Strength, 0.2, 3.0));
	Out.Life = 0.75;
	Out.Colour = Colour * 16000.f;
	Flares.Add(Out);
	// Where it struck: a quick hard glint on the shell.
	Flash(HitCm, 150.0 * Out.Strength, Colour * 60000.f, 0.09, Round->GetVelocity());
}

void ASpaceEffects::Wreck(const FVector& AtCm, const FVector& DriftCm, const double LengthCm, const int32 Pieces)
{
	for (int32 Index = 0; Index < Pieces && Chunks.Num() < 260; ++Index)
	{
		FChunk Out;
		const FVector Way = AnyWay();
		Out.AtCm = AtCm + Way * LengthCm * 0.3 * Unit();
		Out.VelocityCm = DriftCm + Way * (350.0 + 2400.0 * Unit() * Unit()) * FMath::Clamp(LengthCm / 2000.0, 0.6, 3.0);
		Out.Turn = FRotationMatrix::MakeFromX(AnyWay()).ToQuat();
		Out.SpinAxis = AnyWay();
		Out.SpinRate = 0.4 + 2.6 * Unit();
		// Plates and spars of her: each longer than it is wide, and wider than it is thick.
		const double Big = LengthCm * (0.035 + 0.13 * Unit() * Unit());
		Out.SizeCm = FVector(Big, Big * (0.3 + 0.5 * Unit()), Big * (0.06 + 0.2 * Unit()));
		Out.Life = 6.0 + 6.0 * Unit();
		Chunks.Add(Out);
	}
}

// --- every frame -----------------------------------------------------------------------------

void ASpaceEffects::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bBuilt)
	{
		bBuilt = true;
		GlowShapes = Shapes(TEXT("Glows"), TEXT("/Engine/BasicShapes/Sphere.Sphere"), TEXT("/Game/Space/Fx/M_FxGlow.M_FxGlow"), 4);
		FireShapes = Shapes(TEXT("Fires"), TEXT("/Engine/BasicShapes/Sphere.Sphere"), TEXT("/Game/Space/Fx/M_FxFire.M_FxFire"), 4);
		RingShapes = Shapes(TEXT("Rings"), TEXT("/Engine/BasicShapes/Plane.Plane"), TEXT("/Game/Space/Fx/M_FxRing.M_FxRing"), 4);
		ShieldShapes = Shapes(TEXT("Shields"), TEXT("/Engine/BasicShapes/Sphere.Sphere"), TEXT("/Game/Space/Fx/M_FxShield.M_FxShield"), 8);
		PlumeShapes = Shapes(TEXT("Plumes"), TEXT("/Engine/BasicShapes/Cone.Cone"), TEXT("/Game/Space/Fx/M_FxPlume.M_FxPlume"), 4);
		if (HasJets()) { JetShapes = Shapes(TEXT("Jets"), TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/Art/Ships/V7/Wyvern/Refit/M_WyvernExhaust.M_WyvernExhaust"), 18); }
		if (FParse::Param(FCommandLine::Get(), TEXT("HotAir")) && FPackageName::DoesPackageExist(TEXT("/Game/Materials/PBR/M_HotAir")))
		{
			AirShapes = Shapes(TEXT("HotAirs"), TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/Materials/PBR/M_HotAir.M_HotAir"), 9);
			UE_LOG(LogTemp, Display, TEXT("[hot air] on"));
		}
		ChunkShapes = Shapes(TEXT("Chunks"), TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/Space/Fx/M_FxChunk.M_FxChunk"), 4);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
			Lamp->SetupAttachment(Root);
			Lamp->SetUsingAbsoluteLocation(true);
			Lamp->SetIntensityUnits(ELightUnits::Lumens);
			Lamp->SetIntensity(0.f);
			Lamp->SetLightColor(FLinearColor(1.f, 0.62f, 0.28f));
			Lamp->SetAttenuationRadius(12000.f);
			Lamp->SetCastShadows(false);
			Lamp->RegisterComponent();
			Lamps.Add(Lamp);
		}
	}
	const double Dt = DeltaSeconds;
	// About the eye, so the numbers stay small anywhere in the system.
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const FVector Eye = Player && Player->PlayerCameraManager ? Player->PlayerCameraManager->GetCameraLocation() : EyeCm;
	EyeCm = Eye;
	SetActorLocation(Eye);

	TArray<FTransform> Places;
	TArray<float> Numbers;
	Lit.Reset();

	// Soft lights: flashes and sparks, then this frame's shots, lamps and beams.
	Places.Reserve(Glows.Num() + FrameGlows.Num());
	Numbers.Reserve((Glows.Num() + FrameGlows.Num()) * 4);
	for (int32 Index = Glows.Num() - 1; Index >= 0; --Index)
	{
		FGlow& Each = Glows[Index];
		Each.Age += Dt;
		if (Each.Age >= Each.Life)
		{
			Glows.RemoveAtSwap(Index);
			continue;
		}
		Each.AtCm += Each.VelocityCm * Dt;
		const double T = Each.Age / Each.Life;
		const double Far = FVector::Dist(Each.AtCm, Eye);
		const double True = FMath::Lerp(Each.SizeFrom, Each.SizeTo, T);
		const double Near = Each.Stretch > 0.0 && !PriorRounds() ? NearOf(Each.AtCm, Each.Streak, Each.Stretch, Eye) : 1.e6;
		const double Wide = Each.Stretch > 0.0 ? FMath::Max(FMath::Min(True, Near * .008), Far * LeastWidthPerCm) : True;
		const float Fade = FMath::Pow(static_cast<float>(1.0 - T), Each.FadePower) * static_cast<float>(FMath::Clamp(True / Wide, 0.12, 1.0) * LeftNear(Near, 60., 190.));
		if (Each.Stretch > 0.0)
		{
			Places.Add(FTransform(FRotationMatrix::MakeFromX(Each.Streak).ToQuat(), Each.AtCm - Eye, FVector(FMath::Max(Each.Stretch, Wide * 2.0), Wide, Wide) / ShapeCm));
		}
		else
		{
			Places.Add(FTransform(FQuat::Identity, Each.AtCm - Eye, FVector(Wide / ShapeCm)));
		}
		Numbers.Append({Each.Colour.R * Fade, Each.Colour.G * Fade, Each.Colour.B * Fade, Each.Power});
	}
	for (const FFrameGlow& Each : FrameGlows)
	{
		Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, Each.SizeCm / ShapeCm));
		Numbers.Append({Each.Colour.R, Each.Colour.G, Each.Colour.B, Each.Power});
	}
	Draw(GlowShapes, Places, Numbers, 4);

	// Fire.
	Places.Reset();
	Numbers.Reset();
	for (int32 Index = Fires.Num() - 1; Index >= 0; --Index)
	{
		FFire& Each = Fires[Index];
		Each.Age += Dt;
		if (Each.Age >= Each.Life)
		{
			Fires.RemoveAtSwap(Index);
			continue;
		}
		Each.AtCm += Each.VelocityCm * Dt;
		const double T = Each.Age / Each.Life;
		// It swells fast and then slowly: most of its size in the first third of its life.
		const double Grown = 1.0 - FMath::Pow(1.0 - T, 2.6);
		Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, FVector(FMath::Lerp(Each.SizeFrom, Each.SizeTo, Grown) / ShapeCm)));
		Numbers.Append({static_cast<float>(T), Each.Seed, Each.Bright, 0.f});
		if (Each.Lumens > 0.0)
		{
			Lit.Add({Each.AtCm + (Eye - Each.AtCm).GetSafeNormal() * FMath::Lerp(Each.SizeFrom, Each.SizeTo, Grown) * 0.5, Each.Lumens * FMath::Square(1.0 - T), Each.ReachCm, FLinearColor(1.f, 0.62f, 0.28f)});
		}
	}
	Draw(FireShapes, Places, Numbers, 4);

	// Rings.
	Places.Reset();
	Numbers.Reset();
	for (int32 Index = Rings.Num() - 1; Index >= 0; --Index)
	{
		FRing& Each = Rings[Index];
		Each.Age += Dt;
		if (Each.Age >= Each.Life)
		{
			Rings.RemoveAtSwap(Index);
			continue;
		}
		Each.AtCm += Each.VelocityCm * Dt;
		const double T = Each.Age / Each.Life;
		Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, FVector(Each.Size / ShapeCm)));
		// (Out fast at first, slowing: the ring is at this share of the card's half-width.)
		Numbers.Append({Each.Colour.R, Each.Colour.G, Each.Colour.B, static_cast<float>(1.0 - FMath::Square(1.0 - T))});
	}
	Draw(RingShapes, Places, Numbers, 4);

	// Shields struck.
	Places.Reset();
	Numbers.Reset();
	for (int32 Index = Flares.Num() - 1; Index >= 0; --Index)
	{
		FFlare& Each = Flares[Index];
		Each.Age += Dt;
		const AActor* Round = Each.Round.Get();
		if (Each.Age >= Each.Life || !Round)
		{
			Flares.RemoveAtSwap(Index);
			continue;
		}
		const FTransform Frame = Round->GetActorTransform();
		Places.Add(FTransform(Frame.GetRotation(), Frame.TransformPositionNoScale(Each.MiddleCm) - Eye, Each.HalfCm * 2.0 / ShapeCm));
		Numbers.Append({static_cast<float>(Each.Hit.X), static_cast<float>(Each.Hit.Y), static_cast<float>(Each.Hit.Z), static_cast<float>(Each.Age / Each.Life), Each.Strength,
			Each.Colour.R, Each.Colour.G, Each.Colour.B});
	}
	Draw(ShieldShapes, Places, Numbers, 8);

	// Engines' flames.
	Places.Reset();
	Numbers.Reset();
	for (const FFramePlume& Each : FramePlumes)
	{
		Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, Each.SizeCm / ShapeCm));
		Numbers.Append({Each.Colour.R, Each.Colour.G, Each.Colour.B, Each.Level});
	}
	Draw(PlumeShapes, Places, Numbers, 4);
	if (JetShapes)
	{
		Places.Reset();
		Numbers.Reset();
		for (const FFrameJet& Each : FrameJets)
		{
			Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, Each.SizeCm / ShapeCm));
			Numbers.Append(Each.Numbers, 18);
		}
		Draw(JetShapes, Places, Numbers, 18);
	}
	if (AirShapes)
	{
		Places.Reset();
		Numbers.Reset();
		for (const FFrameAir& Each : FrameAirs)
		{
			Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, Each.SizeCm / ShapeCm));
			Numbers.Append(Each.Numbers, 9);
		}
		Draw(AirShapes, Places, Numbers, 9);
	}

	// Wreckage.
	Places.Reset();
	Numbers.Reset();
	for (int32 Index = Chunks.Num() - 1; Index >= 0; --Index)
	{
		FChunk& Each = Chunks[Index];
		Each.Age += Dt;
		if (Each.Age >= Each.Life)
		{
			Chunks.RemoveAtSwap(Index);
			continue;
		}
		Each.AtCm += Each.VelocityCm * Dt;
		Each.Turn = (FQuat(Each.SpinAxis, Each.SpinRate * Dt) * Each.Turn).GetNormalized();
		const double T = Each.Age / Each.Life;
		// (It cools in its first seconds, and at the last dwindles to nothing: gone into the dark, not switched off.)
		Places.Add(FTransform(Each.Turn, Each.AtCm - Eye, Each.SizeCm * (1.0 - FMath::SmoothStep(0.8, 1.0, T)) / ShapeCm));
		Numbers.Append({static_cast<float>(FMath::Pow(FMath::Max(1.0 - T * 2.2, 0.0), 2.0)), 0.f, 0.f, 0.f});
	}
	Draw(ChunkShapes, Places, Numbers, 4);

	// Light on what is near: the brightest few.
	Lit.Sort([](const FLit& A, const FLit& B) { return A.Lumens > B.Lumens; });
	for (int32 Index = 0; Index < Lamps.Num(); ++Index)
	{
		UPointLightComponent* Lamp = Lamps[Index];
		if (Lit.IsValidIndex(Index) && Lit[Index].Lumens > 1000.0)
		{
			Lamp->SetWorldLocation(Lit[Index].AtCm);
			Lamp->SetAttenuationRadius(static_cast<float>(Lit[Index].ReachCm));
			Lamp->SetIntensity(static_cast<float>(Lit[Index].Lumens));
		}
		else if (Lamp->Intensity > 0.f)
		{
			Lamp->SetIntensity(0.f);
		}
	}
	FrameGlows.Reset();
	FramePlumes.Reset();
	FrameJets.Reset();
	FrameAirs.Reset();
}
