#include "SpaceWyvernLift.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceEffects.h"
#include "SpaceGameMode.h"
#include "SpaceSeatLevel.h"
#include "SpaceShipSky.h"
#include "SpaceWyvernPressure.h"

namespace
{
	TAutoConsoleVariable<float> WyvernMistGain(TEXT("space.WyvernMist"), 1.f,
		TEXT("Landing dust, spray and high-load wing condensation opacity. 0 disables the extra draw."));
	TAutoConsoleVariable<float> WyvernExhaustGain(TEXT("space.WyvernExhaust"), 1.f,
		TEXT("Wyvern drive luminance, from 0 to 2. 0 restores the standard ship exhaust."));

	constexpr int32 MistFloats = 7;
	constexpr int32 ExhaustFloats = 18;
	planet::Vec3d WakeAxes(const FVector& P) { return {P.X,P.Y,P.Z}; }
	FVector LiftLocal(const planet::Vec3d& P) { return FVector(P.x,P.y,P.z); }

	template<typename T>
	T* LoadLiftAsset(const TCHAR* Name)
	{
		const FString Package = FString(TEXT("/Game/Art/Ships/V7/Wyvern/Refit/"))+Name;
		if (!FPackageName::DoesPackageExist(Package)) { return nullptr; }
		return LoadObject<T>(nullptr, *(Package+TEXT(".")+Name));
	}

	FLinearColor MistTone(const spaceflight::lift::Medium Surface)
	{
		using M = spaceflight::lift::Medium;
		switch (Surface)
		{
		case M::Sand:   return FLinearColor(.732f,.437f,.232f);
		case M::Snow:   return FLinearColor(.892f,.95f,1.f);
		case M::Rock:   return FLinearColor(.425f,.364f,.317f);
		case M::Silt:   return FLinearColor(.527f,.442f,.297f);
		case M::Pad:    return FLinearColor(.624f,.677f,.69f);
		case M::Spray:  return FLinearColor(.698f,.885f,.978f);
		default:        return FLinearColor(.846f,.93f,1.f);
		}
	}

	void SendWyvernInstances(UInstancedStaticMeshComponent& Batch, const TArray<FTransform>& Shapes, const TArray<float>& Values)
	{
		if (Shapes.IsEmpty())
		{
			if (Batch.GetInstanceCount()) { Batch.ClearInstances(); }
			return;
		}
		// Preserve the proxy and its instance buffers across frames. Only
		// the tail changes size. The UE 5.8 instance manager submits the
		// transform and custom data deltas to the render thread.
		const int32 Prev = Batch.GetInstanceCount();
		for (int32 I=Prev-1; I>=Shapes.Num(); --I) { Batch.RemoveInstance(I); }
		for (int32 I=Prev; I<Shapes.Num(); ++I) { Batch.AddInstance(Shapes[I]); }
		if (Prev > 0)
		{
			Batch.BatchUpdateInstancesTransforms(0, Shapes, false, false, true);
		}
		Batch.SetCustomData(0,Shapes.Num()-1,MakeArrayView(Values.GetData(),Values.Num()),false);
	}
}

TSharedPtr<FSpaceWyvernLift> FSpaceWyvernLift::Build(UStaticMeshComponent& Hull,
	const TArray<FVector4>& NozzlesM, const bool bWarm, const bool bLocalLights)
{
	static const bool bOff = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernLift"));
	if (bOff || !Hull.GetOwner() || !Hull.GetStaticMesh()) { return {}; }
	if (Hull.GetStaticMesh()->GetFName()==TEXT("SM_wyvern3_hull_static")) { return bLocalLights ? BuildAirOnly(Hull,NozzlesM) : nullptr; }
	if (Hull.GetStaticMesh()->GetFName()!=TEXT("SM_wyvern_v7_refit_hull_static")) { return {}; }
	auto* Cowl = LoadLiftAsset<UStaticMesh>(TEXT("SM_wyvern_v7_refit_lift"));
	if (!Cowl) { return {}; }
	auto* Bell = LoadLiftAsset<UStaticMesh>(TEXT("SM_wyvern_v7_refit_lift_bell"));
	auto* Fore = LoadLiftAsset<UStaticMesh>(TEXT("SM_wyvern_v7_refit_lift_fore"));
	auto* Aft = LoadLiftAsset<UStaticMesh>(TEXT("SM_wyvern_v7_refit_lift_aft"));
	if (!Bell || !Fore || !Aft) { return {}; }
	auto Rig = MakeShared<FSpaceWyvernLift>();
	Rig->Root = &Hull;
	Rig->bAmber = bWarm;
	const auto Mount = [&Hull, &Rig](UStaticMeshComponent& Component, UStaticMesh* Model)
	{
		Component.SetupAttachment(&Hull);
		Component.SetMobility(EComponentMobility::Movable);
		Component.SetStaticMesh(Model);
		Component.SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component.SetGenerateOverlapEvents(false);
		Component.SetCanEverAffectNavigation(false);
		Component.SetCastShadow(false);
		Component.bAffectDistanceFieldLighting = false;
		Component.bAffectDynamicIndirectLighting = false;
		Rig->Parts.Add(&Component);
	};
	const auto Solid = [&Hull,&Mount](UStaticMesh* Model, const FVector& P = FVector::ZeroVector)
	{
		auto* Piece = NewObject<UStaticMeshComponent>(Hull.GetOwner());
		Mount(*Piece, Model);
		Piece->SetRelativeLocation(P);
		Piece->RegisterComponent();
		return Piece;
	};
	auto* Frame = Solid(Cowl);
	Rig->Shield[0] = Solid(Fore);
	Rig->Shield[1] = Solid(Aft);
	const auto Indicator=[](UStaticMeshComponent& Part,TWeakObjectPtr<UMaterialInstanceDynamic>& Shared)
	{
		for (int32 I=0; I<Part.GetNumMaterials(); ++I)
		{
			const auto* MI=Part.GetMaterial(I);
			if (!MI || MI->GetFName()!=TEXT("MI_Wyv_Lamp")) { continue; }
			if (!Shared.IsValid()) { Shared=Part.CreateDynamicMaterialInstance(I); }
			else { Part.SetMaterial(I,Shared.Get()); }
		}
	};
	Indicator(*Frame,Rig->Rails);
	Indicator(*Rig->Shield[0].Get(),Rig->Seams);
	Indicator(*Rig->Shield[1].Get(),Rig->Seams);
	for (int32 I=0; I<spaceflight::lift::Wells; ++I)
	{
		auto* Piece = Solid(Bell, LiftLocal(spaceflight::lift::Pivot[I])*100.);
		Rig->Unit[I] = Piece;
		if (bLocalLights && Rig->HasInterlocks())
		{
			const FVector Socket = Piece->GetRelativeLocation()+FVector(8.,0.,-68.);
			Rig->Reflection[I].Build(Hull,Socket,19.f,160.f);
		}
		for (int32 J=0; J<Piece->GetNumMaterials(); ++J)
		{
			const auto* MI = Piece->GetMaterial(J);
			if (!MI || MI->GetFName() != TEXT("MI_Wyv_Drive")) { continue; }
			if (!Rig->Cores.IsValid()) { Rig->Cores = Piece->CreateDynamicMaterialInstance(J); }
			else { Piece->SetMaterial(J, Rig->Cores.Get()); }
		}
	}

	const auto MakeBatch = [&Mount,&Hull](const TCHAR* Material, const TCHAR* Mesh, int32 Channels)
		-> UInstancedStaticMeshComponent*
	{
		auto* Skin = LoadLiftAsset<UMaterialInterface>(Material);
		auto* Card = LoadObject<UStaticMesh>(nullptr,Mesh);
		if (!Skin || !Card) { return nullptr; }
		auto* Particles = NewObject<UInstancedStaticMeshComponent>(Hull.GetOwner());
		Mount(*Particles, Card);
		Particles->SetRemoveSwap();
		Particles->SetNumCustomDataFloats(Channels);
		Particles->SetMaterial(0,Skin);
		Particles->RegisterComponent();
		return Particles;
	};
	static const bool bDry = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernMist"));
	if (!bDry)
	{
		Rig->Fog = MakeBatch(TEXT("M_WyvernMist"), TEXT("/Engine/BasicShapes/Plane.Plane"), MistFloats);
	}
	static const bool bSimple = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernExhaust"));
	if (!bSimple && !NozzlesM.IsEmpty())
	{
		Rig->Exhaust = MakeBatch(TEXT("M_WyvernExhaust"), TEXT("/Engine/BasicShapes/Cube.Cube"), ExhaustFloats);
		Rig->RearM = NozzlesM;
	}
	UE_LOG(LogTemp, Verbose, TEXT("[Wyvern] Lift hardware active, eddies=%d exhaust=%d"),
		Rig->Fog.IsValid() ? 1 : 0,Rig->Exhaust.IsValid() ? 1 : 0);
	return Rig;
}

TSharedPtr<FSpaceWyvernLift> FSpaceWyvernLift::BuildAirOnly(UStaticMeshComponent& Hull, const TArray<FVector4>& NozzlesM)
{
	// (-PriorJets: the plain cone she flew with before. -LandingDust: dust, spray, vapour; off until a film of it has been compared.)
	const bool bJets = ASpaceEffects::HasJets();
	static const bool bDust = FParse::Param(FCommandLine::Get(),TEXT("LandingDust"));
	if (!bJets && !bDust) { return {}; }
	auto Rig = MakeShared<FSpaceWyvernLift>();
	Rig->Root = &Hull;
	Rig->bAirOnly = true;
	const auto MakeBatch = [&Hull,&Rig](const TCHAR* Material, const TCHAR* Mesh, const int32 Channels) -> UInstancedStaticMeshComponent*
	{
		auto* Skin = LoadLiftAsset<UMaterialInterface>(Material);
		auto* Card = LoadObject<UStaticMesh>(nullptr,Mesh);
		if (!Skin || !Card) { UE_LOG(LogTemp, Warning, TEXT("[Wyvern] %s is missing: she flies without it"),Material); return nullptr; }
		auto* Batch = NewObject<UInstancedStaticMeshComponent>(Hull.GetOwner());
		Batch->SetupAttachment(&Hull);
		Batch->SetMobility(EComponentMobility::Movable);
		Batch->SetStaticMesh(Card);
		Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Batch->SetGenerateOverlapEvents(false);
		Batch->SetCanEverAffectNavigation(false);
		Batch->SetCastShadow(false);
		Batch->bAffectDistanceFieldLighting = false;
		Batch->bAffectDynamicIndirectLighting = false;
		Batch->SetRemoveSwap();
		Batch->SetNumCustomDataFloats(Channels);
		Batch->SetMaterial(0,Skin);
		Batch->RegisterComponent();
		Rig->Parts.Add(Batch);
		return Batch;
	};
	if (bDust) { Rig->Fog = MakeBatch(TEXT("M_WyvernMist"), TEXT("/Engine/BasicShapes/Plane.Plane"), MistFloats); }
	if (bJets && !NozzlesM.IsEmpty())
	{
		Rig->Exhaust = MakeBatch(TEXT("M_WyvernExhaust"), TEXT("/Engine/BasicShapes/Cube.Cube"), ExhaustFloats);
		Rig->RearM = NozzlesM;
	}
	UE_LOG(LogTemp, Display, TEXT("[Wyvern] the new hull: fire of the engines %d, landing dust %d"),Rig->Exhaust.IsValid() ? 1 : 0,Rig->Fog.IsValid() ? 1 : 0);
	return Rig;
}

void FSpaceWyvernLift::Remove()
{
	for (auto& Lamp : Reflection) { Lamp.Remove(); }
	for (auto& Link : Parts)
	{
		if (auto* Part = Link.Get()) { Part->DestroyComponent(); }
	}
	Parts.Reset();
}

int32 FSpaceWyvernLift::Cards() const
{
	return Fog.IsValid() ? Fog->GetInstanceCount() : 0;
}

int32 FSpaceWyvernLift::JetsDrawn() const
{
	return Exhaust.IsValid() ? Exhaust->GetInstanceCount() : 0;
}

void FSpaceWyvernLift::Surface(const APlanetActor& Body, const FVector& PlaceCm, const double Dt,
	spaceflight::lift::Flight& Out, const bool bDeck)
{
	using M = spaceflight::lift::Medium;
	AirTime -= Dt;
	const bool bAtGround = Out.Height < 30.;
	const bool bHasAir = Out.Density > .001;
	if (!bAtGround && !bHasAir) { return; }
	// Reuse the most recent nearby weather. The climate sample is only
	// needed when the downwash can actually reach a natural surface.
	if (AirTime <= 0. || Region.Get()!=&Body || (bAtGround && Dust==M::None)
		|| (bAtGround && FVector::DistSquared(PlaceCm,SampleCentre)>530.*530.))
	{
		AirTime = bAtGround ? .21 : .52;
		Region = &Body;
		if (bHasAir)
		{
			const planet::Weather Weather = Body.WeatherAt(PlaceCm);
			Wind = PlanetUnreal::Direction(Weather.windMps);
			Humidity = FMath::Clamp(.17 + Weather.cloud*.74 + Weather.shower*.55, 0., 1.);
			if (Body.Visual().Archetype == EPlanetArchetype::Desert) { Humidity*=.27; }
		}
		else
		{
			Wind = FVector::ZeroVector;
			Humidity = 0.;
		}
		SampleCentre = PlaceCm;
		Dust = bDeck ? M::Pad : M::None;
		if (bAtGround && !bDeck)
		{
			const auto Dir = planet::normalized(Body.ToPlanetM(PlaceCm));
			const auto Ground = Body.Terrain().sampleAt(Dir);
			const auto Zone = Body.Terrain().climateAt(Dir,Ground.heightM);
			Dust = Body.IsBare() || !bHasAir ? M::Rock :
				Body.Visual().bHasWater && Ground.underWater() ? M::Spray :
				Zone.temperatureC < -1. && Zone.moisture > .21 ? M::Snow :
				Zone.moisture < .19 || Body.Visual().Archetype==EPlanetArchetype::Desert ? M::Sand :
				Ground.wearMask > .8f ? M::Rock : M::Silt;
		}
	}
	Out.Surface = bAtGround ? (bDeck ? M::Pad : Dust) : M::None;
	Out.Humidity = Humidity;
	Out.Wind = WakeAxes(Wind);
}

void FSpaceWyvernLift::DrawMist(const FTransform& Pose, const FVector& EyeCm, const float Scale)
{
	UInstancedStaticMeshComponent* Batch = Fog.Get();
	if (!Batch) { return; }
	Quads.Reset();
	Data.Reset();
	for (int32 I=0; I<Move.Count && Scale > 0.f; ++I)
	{
		const auto& Cloud = Move.Mist[I].Shape;
		const FVector At = LiftLocal(Cloud.At)*100.;
		const FVector ToEye = EyeCm-At;
		const double D = ToEye.Size();
		using M = spaceflight::lift::Medium;
		const double Scatter = Cloud.Kind==M::Pad ? 1.68 : Cloud.Kind==M::Vapour ? 1.185 : 1.;
		const double Alpha = Scale*Cloud.Alpha*Scatter*FMath::SmoothStep(76.,285.,D);
		if (Alpha < .009) { continue; }
		const FVector Normal = ToEye/D;
		const FVector Long = FVector::VectorPlaneProject(LiftLocal(Cloud.Span),Normal);
		const double Wide = Cloud.Width;
		const double Span = Long.Size();
		if (Wide*1.e5 < D || Span < .004) { continue; }
		const FQuat Face = FRotationMatrix::MakeFromXZ(Long, Normal).ToQuat();
		// Engine plane is 100 cm across. Its local X follows motion in the
		// viewing plane, so a vortex never turns edge-on between frames.
		Quads.Add(FTransform(Pose.InverseTransformRotation(Face), Pose.InverseTransformPositionNoScale(At),
			FVector(FMath::Max(Span,Wide), Wide, 1.)));
		const auto C = MistTone(Cloud.Kind);
		Data.Append({C.R,C.G,C.B,static_cast<float>(Alpha),static_cast<float>(Cloud.Phase),
			static_cast<float>(Cloud.Age),Cloud.Kind==spaceflight::lift::Medium::Vapour ? .14f : .93f});
	}
	SendWyvernInstances(*Batch,Quads,Data);
}


void FSpaceWyvernLift::DrawExhaust(const FTransform& Pose, const FCommand& Pilot, const double Air, const float Scale)
{
	auto* Into = Exhaust.Get();
	LengthM[0]=LengthM[1]=0.;
	if (!Into) { return; }
	if (Scale <= 0.f)
	{
		if (JetsDrawn()) { Into->ClearInstances(); }
		return;
	}
	Quads.Reset();
	Data.Reset();
	const float Atmosphere = static_cast<float>(FMath::Clamp(Air,.0,1.));
	const float Amber = bAmber ? 1.f : 0.f;
	const auto Emit = [this, &Pose, Scale, Atmosphere, Amber](const FVector& MouthCm, const FVector& Axis,
		const double RadiusCm, const double Aspect, const double TravelCm, const double Level, const double Boost,
		const double Seed, const double SleeveCm=0., const double Coil=0.)
	{
		if (TravelCm < 3. || Level < .022) { return; }
		// X is the major axis of the machined ellipse. A plain 100 cm
		// box holds each volume, oriented along local Z. Send two world
		// axes for transforming the current camera ray inside the shader.
		const FQuat Tilt = FRotationMatrix::MakeFromZX(Axis,FVector::RightVector).ToQuat();
		const FVector LocalX = Pose.TransformVectorNoScale(Tilt.GetAxisX());
		const FVector LocalZ = Pose.TransformVectorNoScale(Tilt.GetAxisZ());
		const double SizeCm = TravelCm+SleeveCm;
		Quads.Add(FTransform(Tilt, MouthCm+Axis*((TravelCm-SleeveCm)*.5),FVector(RadiusCm*.04,RadiusCm*.04/Aspect,SizeCm*.01)));
		Data.Append({static_cast<float>(LocalX.X),static_cast<float>(LocalX.Y),static_cast<float>(LocalX.Z),
			static_cast<float>(LocalZ.X),static_cast<float>(LocalZ.Y),static_cast<float>(LocalZ.Z),
			static_cast<float>(Aspect),static_cast<float>(RadiusCm/SizeCm),static_cast<float>(2100./RadiusCm),
			static_cast<float>(Level)*Scale,static_cast<float>(Boost),Atmosphere,static_cast<float>(Seed),Amber,
			static_cast<float>(SleeveCm/SizeCm),static_cast<float>(Coil),static_cast<float>(Level),0.f});
	};
	if (Pilot.MainDrive > .022 && !Pilot.bLanded)
	{
		const double Level = Pilot.MainDrive;
		const double Tail = 125.+540.*Level+146.*Pilot.Boost+(1.-Atmosphere)*100.*Level;
		for (int32 I=0; I<RearM.Num(); ++I)
		{
			const FVector4& Port = RearM[I];
			const bool bMain = Port.W > .5;
			if (Pilot.Vanes && bMain)
			{
				const int32 Side = Port.Y>0. ? 1 : 0;
				const auto& Jet = Pilot.Vanes->Jets[Side];
				const FVector Exit = FVector(Jet.MouthXM(),Port.Y,spaceflight::vane::PivotZM)*100.;
				const auto* Loop = Pilot.Induction;
				const double Length = Loop ? Loop->JetLengthCm(Jet.Level,Pilot.Boost)
					: 50.+472.*Jet.Level+146.*Pilot.Boost+(1.-Atmosphere)*100.*Jet.Level;
				Emit(Exit,-FVector::ForwardVector,Jet.RadiusM()*100.,Jet.Aspect(),Length,Jet.Level,
					Pilot.Boost,.113+.192*I,Loop ? Loop->SleeveCm : 0.,Loop ? Loop->Coil : 0.);
				if (Jet.Level>=.022) { LengthM[Side]=Length*.01; }
				continue;
			}
			if (bAirOnly)
			{
				// Her nozzles are wider and nearly round (wyvern2_hull.NOZZLE); the main fire starts at the hoops inside.
				Emit(FVector(bMain ? -965. : -770.,Port.Y*100.,Port.Z*100.),-FVector::ForwardVector,Port.W*(bMain ? 86.+8.*Level : 69.+9.*Level),bMain ? 1.064 : 1.,
					Tail*(bMain ? 1. : .236),bMain ? Level : Level*.81,Pilot.Boost,.113+.192*I,bMain ? 82. : 0.);
				if (auto* Show = bMain ? ASpaceEffects::Get(Into) : nullptr)
				{
					Show->HotAir(Pose.TransformPositionNoScale(FVector(-965.,Port.Y*100.,Port.Z*100.)),Pose.TransformVectorNoScale(-FVector::ForwardVector),
						Pose.TransformVectorNoScale(FVector::RightVector),Port.W*90.,Level,Atmosphere);
				}
				continue;
			}
			const double Radius = Port.W*(69.+9.*Level);
			const FVector Mouth(bMain ? -963. : -789.,Port.Y*100.,bMain ? 151.3 : Port.Z*100.);
			Emit(Mouth,-FVector::ForwardVector,Radius,bMain ? 1.297 : 1.,Tail*(bMain ? 1. : .236),
				bMain ? Level : Level*.81,Pilot.Boost,.113+.192*I);
		}
	}
	for (int32 I=0; I<spaceflight::lift::Wells && !bAirOnly; ++I)	// (no bells under the new hull for these to come out of)
	{
		const auto& Jet = Move.Jets[I];
		if (Jet.Thrust < .022) { continue; }
		const FVector Axis = LiftLocal(Jet.DrawDirection());
		const FVector Exit = LiftLocal(spaceflight::lift::Pivot[I])*100.+Axis*(spaceflight::lift::Lip*100.-3.);
		const double Gap = FMath::Max(0.,Pilot.Height*100.+Exit.Z-4.);
		const double Travel = FMath::Min(44.+255.*Jet.Thrust,Gap);
		Emit(Exit,Axis,26.2,1.,Travel,Jet.Thrust*.765,0.,.27+.209*I);
	}
	SendWyvernInstances(*Into,Quads,Data);
}

void FSpaceWyvernLift::Illuminate(const FCommand& Pilot, const bool bVisible)
{
	if (!HasInterlocks()) { return; }
	const bool bArmed = Pilot.Spool>.055 && ((Pilot.bLanded && Pilot.bReady) || Move.Aperture>.001);
	const bool bRelease = bArmed && Move.Aperture<.968;
	const bool bOpen = bArmed && !bRelease;
	const bool bWork = Pilot.bService && Pilot.Gear>.76;
	const bool bOn = bVisible && (bWork || bArmed);
	const int32 Status = !bOn ? 0 : bRelease ? 1 : bOpen ? 2 : 3;
	const FLinearColor Blue(.088f,.58f,1.f);
	const FLinearColor White(1.f,.783f,.495f);
	const FLinearColor Amber(1.f,.228f,.018f);
	const FLinearColor Color = bOpen && !bAmber ? Blue : bArmed ? Amber : White;
	if (Status!=LastState)
	{
		static const FName ColorParameter(TEXT("EmissiveColor"));
		Rails->SetVectorParameterValue(ColorParameter,Color);
		Seams->SetVectorParameterValue(ColorParameter,bRelease ? Amber : FLinearColor(.04f,.91f,.47f));
		LastState=Status;
	}
	const float Stroke=static_cast<float>(Move.Aperture);
	const float Rail=!bOn ? 0.f : bRelease ? 2380.f+2550.f*(4.f*Stroke*(1.f-Stroke)) :
		bOpen ? 1980.f+static_cast<float>(Move.Jets[0].Thrust)*1550.f : 1330.f;
	const float Witness=!bOn || bOpen ? 0.f : bRelease ? 3200.f : 1950.f;
	static const FName GlowParameter(TEXT("EmissiveStrength"));
	if (LastRail<0.f || FMath::Abs(Rail-LastRail)>34.f)
	{
		LastRail=Rail;
		Rails->SetScalarParameterValue(GlowParameter,Rail);
	}
	if (Witness!=LastWitness)
	{
		LastWitness=Witness;
		Seams->SetScalarParameterValue(GlowParameter,Witness);
	}
	if (!Pilot.bDirect) { return; }
	for (int32 I=0; I<spaceflight::lift::Wells; ++I)
	{
		const float Jet=static_cast<float>(Move.Jets[I].Thrust);
		const float Power=!bOn ? 0.f : bOpen ? 26500.f+Jet*35900.f : bRelease ? 20200.f : 15200.f;
		Reflection[I].Set(Color,Power);
	}
}

const spaceflight::lift::GroundField* FSpaceWyvernLift::GroundInfluence(const APlanetActor* Body) const
{
	return Field.Active() && Region.Get()==Body && GFrameCounter-SampleFrame<=1 ? &Field : nullptr;
}

void FSpaceWyvernLift::Tick(const double Dt, const FCommand& Pilot)
{
	Field.RadiusM = 0.;
	const auto* Mount = Root.Get();
	if (Dt <= 0. || !Mount || !Mount->GetWorld()) { return; }
	const auto* PC = Mount->GetWorld()->GetFirstPlayerController();
	const APlayerCameraManager* Camera = PC ? PC->PlayerCameraManager : nullptr;
	const FTransform& Pose = Mount->GetComponentTransform();
	const FVector Centre = Pose.GetLocation();
	const FVector Eye = Camera ? Camera->GetCameraLocation() : Centre;
	const double Range = FVector::DistSquared(Centre,Eye);
	if ((!Pilot.bDirect && Range > 39000.*39000.) || Mount->GetOwner()->IsHidden())
	{
		Illuminate(Pilot,false);
		if (Cards()) { Fog->ClearInstances(); }
		if (JetsDrawn()) { Exhaust->ClearInstances(); }
		bExhaust = false;
		LengthM[0]=LengthM[1]=0.;
		return;
	}
	const APlanetActor* Planet = Pilot.Planet;
	if (!Planet)
	{
		const auto* Game = Mount->GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		if (Game) { Planet=Game->BodyAt(Centre); }
	}
	const bool bCockpit = Pilot.bDirect && PC && PC->GetViewTarget()==Mount->GetOwner() && Range < 1090.*1090.;
	const float Gain = FMath::Clamp(WyvernMistGain.GetValueOnGameThread(),0.f,2.f);
	spaceflight::lift::Flight In;
	In.Centre = WakeAxes(Centre*.01);
	In.Velocity = WakeAxes(Pilot.VelocityCm*.01);
	In.Forward = WakeAxes(Pose.GetUnitAxis(EAxis::X));
	In.Right = WakeAxes(Pose.GetUnitAxis(EAxis::Y));
	In.Up = WakeAxes(Pose.GetUnitAxis(EAxis::Z));
	In.Vertical = Planet ? WakeAxes(Planet->UpAt(Centre)) : In.Up;
	In.Density = Pilot.Density >= 0. ? Pilot.Density : !Planet ? 0. :
		spaceflight::AirDensity(*Planet,FVector::Dist(Centre,Planet->GetActorLocation())*.01-Planet->Terrain().radiusM());
	In.Height = Pilot.Height;
	In.Gear = Pilot.Gear;
	In.Braking = Pilot.bBrake;
	In.Assisted = Pilot.bAssisted;
	In.Spool = Pilot.Spool;
	In.Landed = Pilot.bLanded;
	In.Ready = Pilot.bReady;
	In.Wingtips = Pilot.Vanes!=nullptr;
	In.Particles = Camera && Fog.IsValid() && Gain>0.f && Range < 27000.*27000.
		&& (!bCockpit || In.Height < 25.);
	// Sediment can collect on the hull even with translucent mist hidden.
	const bool bGround = !bAirOnly || Fog.IsValid();
	if (Planet && !In.Landed && bGround && (In.Particles || (Pilot.bDirect && In.Height < 26.)))
	{
		Surface(*Planet,Centre,Dt,In,Pilot.bDeck);
	}
	Move.Step(Dt,In);
	if (bGround && Pilot.bDirect && Planet && !Planet->IsBare() && !Pilot.bDeck && !In.Landed && In.Height<23.)
	{
		Field = Move.Footprint(In);
		SampleFrame = GFrameCounter;
	}
	Illuminate(Pilot,Range<9500.*9500.);
	if (LastAperture!=Move.Aperture)
	{
		const double SlideCm = 100.*spaceflight::lift::DoorTravel*Move.Aperture;
		if (auto* Fore=Shield[0].Get()) { Fore->SetRelativeLocation(FVector(SlideCm,0.,0.)); }
		if (auto* Aft=Shield[1].Get()) { Aft->SetRelativeLocation(FVector(-SlideCm,0.,0.)); }
		LastAperture = Move.Aperture;
	}
	const float Glow=static_cast<float>(Move.Aperture * (1180.+Move.Jets[0].Thrust*3460.));
	if (Cores.IsValid() && (FMath::Abs(Glow-LastGlow)>16.f || (Glow==0.f && LastGlow!=0.f)))
	{
		Cores->SetScalarParameterValue(TEXT("EmissiveStrength"),Glow);
		LastGlow=Glow;
	}

	// (By night the fire follows the eye like everything else on her that glows.)
	const float Level = FMath::Clamp(WyvernExhaustGain.GetValueOnGameThread(),0.f,2.f) * (bAirOnly ? 1.5f*FSpaceSeatLevel::Fire() : 1.f);
	bExhaust = Level>0.f && Exhaust.IsValid() && Range < 32000.*32000.;
	if (bExhaust || JetsDrawn())
	{
		DrawExhaust(Pose,Pilot,In.Density,bExhaust && !bCockpit ? Level : 0.f);
	}
	auto* Show = (!bAirOnly && Move.Jets[0].Thrust>.035 && !bCockpit && !bExhaust) ? ASpaceEffects::Get(Mount) : nullptr;
	for (int32 I=0; I<spaceflight::lift::Wells; ++I)
	{
		auto* Bell = Unit[I].Get();
		if (!Bell) { continue; }
		const auto& Actuator = Move.Jets[I];
		const auto Turn = FQuat(FVector::ForwardVector,Actuator.Roll) * FQuat(FVector::RightVector,Actuator.Pitch);
		if (!Bell->GetRelativeRotation().Quaternion().Equals(Turn,.00037))
		{
			Bell->SetRelativeRotation(Turn);
		}
		if (Show)
		{
			const FVector Direction = Pose.TransformVectorNoScale(LiftLocal(Actuator.DrawDirection()));
			const FVector Socket = Pose.TransformPositionNoScale(LiftLocal(spaceflight::lift::Pivot[I])*100.);
			const FVector Exit = Socket+Direction*(spaceflight::lift::Lip*100.);
			const double Length = 2.5+11.*Actuator.Thrust;
			const double Radius = FMath::Clamp((In.Height*100.-5.) / Length,8.5,21.);
			const FLinearColor Heat(5900.f,30800.f,61600.f);
			Show->Plume(Exit,Direction,Radius,Actuator.Thrust,Heat);
			Show->Glint(Exit,50.,Heat*static_cast<float>(Actuator.Thrust*.17),2.);
		}
	}
	if (In.Particles || Cards()) { DrawMist(Pose,Eye,In.Particles ? Gain : 0.f); }
}

