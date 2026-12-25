#include "SpaceShip.h"

#include "Components/BoxComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceEffects.h"
#include "SpaceMechAudio.h"
#include "SpaceSeatLevel.h"
#include "SpaceWyvernConsole.h"
#include "SpaceWyvernAero.h"
#include "SpaceWyvernAttitude.h"
#include "SpaceWyvernCabin.h"
#include "SpaceWyvernNavigator.h"
#include "SpaceWyvernEntry.h"
#include "SpaceWyvernFinish.h"
#include "SpaceWyvernFitter.h"
#include "SpaceWyvernGlass.h"
#include "SpaceWyvernHelm.h"
#include "SpaceWyvernLanding.h"
#include "SpaceWyvernLift.h"
#include "SpaceWyvernSecond.h"
#include "SpaceWyvernService.h"
#include "SpaceWyvernTransferRig.h"
#include "SpaceWyvernWorkLight.h"

namespace
{
	UStaticMesh* LoadWyvernPart(const TCHAR* Part)
	{
		const FString Package = wyvern2::Package(Part);
		if (!FPackageName::DoesPackageExist(Package))
		{
			return nullptr;
		}
		const FString Path = Package + TEXT(".") + FPackageName::GetShortName(Package);
		return LoadObject<UStaticMesh>(nullptr, *Path);
	}

	enum EWyvernLight { WyDrive, WyPort, WyStarboard, WyLamp, WyPanel, WyLock, WyAmber, WyCount };
	const FName WyvernMaterials[WyCount] = {
		TEXT("MI_Wyv_Drive"), TEXT("MI_Wyv_Port"), TEXT("MI_Wyv_Stbd"), TEXT("MI_Wyv_Lamp"),
		TEXT("MI_Wyv_Cool"), TEXT("MI_Wyv_Lock"), TEXT("MI_Wyv_Amber")
	};

	template<typename T>
	void RemoveWyvernPart(TObjectPtr<T>& Part)
	{
		if (Part)
		{
			Part->DestroyComponent();
			Part = nullptr;
		}
	}

	UMaterialInstanceDynamic* WyvernMaterialInstance(UStaticMeshComponent* Component, const FName Name,
		UMaterialInterface* Replacement = nullptr)
	{
		for (int32 Index = 0; Index < Component->GetNumMaterials(); ++Index)
		{
			const UMaterialInterface* Material = Component->GetMaterial(Index);
			if (Material && Material->GetFName() == Name)
			{
				// The second hull wears a paint in more than one place: they are switched together.
				UMaterialInstanceDynamic* Shared = Component->CreateDynamicMaterialInstance(Index,Replacement);
				for (int32 Other = Index + 1; Shared && Other < Component->GetNumMaterials(); ++Other)
				{
					const UMaterialInterface* Same = Component->GetMaterial(Other);
					if (Same && Same->GetFName() == Name) { Component->SetMaterial(Other, Shared); }
				}
				return Shared;
			}
		}
		return nullptr;
	}

	void FitServiceQuery(UBoxComponent* Query, const double DropCm)
	{
		Query->SetBoxExtent(FVector(90.0, 12.0, 45.0 + DropCm * 0.5), false);
		Query->SetRelativeLocation(FVector(325.0, -288.0, 15.0 - DropCm * 0.5));
	}

	// Same pivot and axis as build_wyvern_refit.py, mirrored across ship Y on
	// import. The hinges sweep backwards along each wing and follow its camber.
	void MoveWyvernSpoiler(UStaticMeshComponent* Mesh, double& Degrees, const double Side, const double Target, const double Dt)
	{
		if (!Mesh || Target == Degrees)
		{
			return;
		}
		Degrees += (Target - Degrees) * (1.0 - FMath::Exp(-11.0 * Dt));
		if (FMath::Abs(Target - Degrees) < 0.025)
		{
			Degrees = Target;
		}
		const bool bSecond = wyvern2::Chosen();
		const FVector HingeCm = bSecond ? wyvern2::HingeCm * FVector(1., Side, 1.) : FVector(-472.6, Side * 535.0, 167.5);
		const FVector Axis = (bSecond ? wyvern2::HingeAxis * FVector(1., Side, 1.) : FVector(-0.268, Side, -0.147)).GetSafeNormal();
		const FQuat Q(Axis, Side * FMath::DegreesToRadians(Degrees));
		Mesh->SetRelativeLocationAndRotation(HingeCm - Q.RotateVector(HingeCm), Q);
	}
}

UStaticMesh* ASpaceShip::ResolveWyvernRefit(const FString& BasePath)
{
	static const bool bUseRefit = !FParse::Param(FCommandLine::Get(), TEXT("NoWyvernRefit"));
	if (bUseRefit && BasePath == TEXT("/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_hull_static"))
	{
		return LoadWyvernPart(TEXT("hull_static"));
	}
	return nullptr;
}

void ASpaceShip::BuildWyvernRefit()
{
	StopWyvernSound();
	if (WyvernFinish.IsValid())
	{
		WyvernFinish->Remove();
		WyvernFinish.Reset();
	}
	if (WyvernAero.IsValid())
	{
		WyvernAero->Remove();
		WyvernAero.Reset();
	}
	if (WyvernAttitude.IsValid())
	{
		WyvernAttitude->Remove();
		WyvernAttitude.Reset();
	}
	if (WyvernEntry.IsValid())
	{
		WyvernEntry->Remove();
		WyvernEntry.Reset();
	}
	if (WyvernLift.IsValid())
	{
		WyvernLift->Remove();
		WyvernLift.Reset();
	}
	if (WyvernCabin.IsValid())
	{
		WyvernCabin->Remove();
		WyvernCabin.Reset();
	}
	if (WyvernTransfer)
	{
		WyvernTransfer->Remove();
		WyvernTransfer.Reset();
	}
	if (WyvernNavigator)
	{
		WyvernNavigator->Remove();
		WyvernNavigator.Reset();
	}
	RemoveWyvernPart(PortSpoiler);
	RemoveWyvernPart(StarboardSpoiler);
	RemoveWyvernPart(ServiceWorkLight);
	RemoveWyvernPart(ServiceBody);
	RemoveWyvernPart(ServiceDoor);
	RemoveWyvernPart(ServiceQuery);
	RemoveWyvernPart(WyvernChair);
	ChairIndicator = nullptr;
	ChairLight = INDEX_NONE;
	RemoveWyvernPart(WyvernBurnGate);
	RemoveWyvernPart(WyvernHoldKey);
	RemoveWyvernPart(WyvernStops);
	WyvernThumbLamps.Reset();
	WyvernThumbPress = FVector2D(-1., -1.);
	RemoveWyvernPart(WyvernStick);
	RemoveWyvernPart(WyvernThrottle);
	RemoveWyvernPart(WyvernBank);
	RemoveWyvernPart(WyvernFaceplate);
	WyvernInk=nullptr;
	for (auto& Cap : WyvernSwitches)
	{
		RemoveWyvernPart(Cap);
	}
	WyvernSwitches.Reset();
	WyvernIndicators.Reset();
	WyvernRollRad = 0.;
	IndicatorMask = INDEX_NONE;
	ServiceLamps.Reset();
	ResetServiceHatch();
	WyvernLights.Reset();
	WyvernCanopy = nullptr;
	if (WyvernGlass) { WyvernGlass->Remove(); }
	WyvernGlass.Reset();
	FilterDialDeg = 0.;
	if (!bWyvernRefit)
	{
		return;
	}
	if (!bShell)
	{
		WyvernLift = FSpaceWyvernLift::Build(*Hull, Class().NozzlesM,false,true);
		WyvernEntry = FSpaceWyvernEntry::Build(*Hull);
		auto Kit = MakeShared<FSpaceWyvernCabin>();
		if (Kit->Install(*this, Hull, LoadWyvernPart)) { WyvernCabin = Kit; }
	}
	if (!WyvernConsole)
	{
		WyvernConsole = NewObject<USceneComponent>(this);
		WyvernConsole->SetupAttachment(Hull);
		WyvernConsole->SetMobility(EComponentMobility::Movable);
		WyvernConsole->SetRelativeTransform(wyvern::console::Placement(wyvern2::Chosen()));
		WyvernConsole->RegisterComponent();
	}
	const auto Mount = [this](USceneComponent* Parent, const TCHAR* Suffix) -> UStaticMeshComponent*
	{
		UStaticMesh* Model = LoadWyvernPart(Suffix);
		const auto* Carrier = Cast<UStaticMeshComponent>(Parent);
		if (!Model || !Parent || (Carrier && !Carrier->GetStaticMesh()) || !Hull->GetStaticMesh())
		{
			return nullptr;
		}
		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(this);
		Mesh->SetupAttachment(Parent);
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetStaticMesh(Model);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->RegisterComponent();
		return Mesh;
	};
	PortSpoiler = Mount(Hull, TEXT("spoiler_port"));
	StarboardSpoiler = Mount(Hull, TEXT("spoiler_stbd"));
	WyvernChair = Mount(Hull, TEXT("chair"));
	if (WyvernChair)
	{
		ChairIndicator = WyvernMaterialInstance(WyvernChair, WyvernMaterials[WyLock]);
		WyvernNavigator = FSpaceWyvernNavigator::Build(*this,*Hull,*WyvernChair,LoadWyvernPart,!bShell);
	}
	ResetPilotChair();
	// Keep the whole control pair on the same revision. With an older
	// cook the original levers and their prior hand poses still work.
	static const bool bOmitGrips = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernGrips"));
	if (!bShell && !bOmitGrips)
	{
		WyvernStick = Mount(Hull,TEXT("column"));
		WyvernThrottle = Mount(Hull,TEXT("quadrant"));
		WyvernStops = Mount(Hull,TEXT("grip_stops"));
		WyvernBurnGate = Mount(WyvernThrottle,TEXT("burn_gate"));
		WyvernHoldKey = Mount(WyvernStick,TEXT("hold_key"));
	}
	if (WyvernStops && WyvernHoldKey && WyvernBurnGate)
	{
		WyvernThumbPress = FVector2D::ZeroVector;
		if (WyvernChair && !bShell) { WyvernTransfer = FSpaceWyvernTransfer::Build(*Hull,*WyvernChair,LoadWyvernPart); }
		WyvernThumbLamps.Add(WyvernMaterialInstance(WyvernThrottle,WyvernMaterials[WyAmber]));
		WyvernThumbLamps.Add(WyvernMaterialInstance(WyvernBurnGate,WyvernMaterials[WyAmber]));
		WyvernThumbLamps.Add(WyvernMaterialInstance(WyvernStick,WyvernMaterials[WyPanel]));
		WyvernThumbLamps.Add(WyvernMaterialInstance(WyvernHoldKey,WyvernMaterials[WyPanel]));
		WyvernThumbLamps.Add(WyvernMaterialInstance(WyvernThrottle,WyvernMaterials[WyPanel]));
	}
	else
	{
		RemoveWyvernPart(WyvernBurnGate);
		RemoveWyvernPart(WyvernHoldKey);
		RemoveWyvernPart(WyvernStops);
		RemoveWyvernPart(WyvernStick);
		RemoveWyvernPart(WyvernThrottle);
		WyvernStick = Mount(Hull,TEXT("stick"));
		WyvernThrottle = Mount(Hull,TEXT("throttle"));
	}
	if (HasMovingControls())
	{
		if (!bShell) { WyvernAttitude = FSpaceWyvernAttitude::Build(*WyvernConsole,LoadWyvernPart); }
		if (!WyvernAttitude.IsValid()) { WyvernBank = Mount(WyvernConsole, TEXT("bank")); }
		// Install frames and actuators as one set. Both generations share
		// the same keyed sockets and indicator interface. Keep the original
		// control bank available when the optional close-up kit isn't cooked.
		static const bool bOmitFrames=FParse::Param(FCommandLine::Get(),TEXT("NoWyvernFaceplate"));
		if (WyvernTransfer && !bOmitFrames && LoadWyvernPart(TEXT("selector")) && LoadWyvernPart(TEXT("tactile")))
		{
			WyvernFaceplate=Mount(WyvernConsole,TEXT("faceplate"));
			if (WyvernFaceplate)
			{
				WyvernFaceplate->SetCastShadow(false);
				WyvernFaceplate->bAffectDynamicIndirectLighting=false;
				WyvernFaceplate->bAffectDistanceFieldLighting=false;
				// Load once with the matching physical panel. A hull can
				// still be flown with just the built-in instrument font.
				const FString Lettering=TEXT("/Game/Art/Ships/V7/Wyvern/Refit/T_WyvernInk");
				if (FPackageName::DoesPackageExist(Lettering) && !FParse::Param(FCommandLine::Get(),TEXT("NoWyvernInk")))
				{
					WyvernInk=LoadObject<UTexture2D>(nullptr,*(Lettering+TEXT(".T_WyvernInk")));
				}
			}
		}
		for (int32 Id = 0; Id < wyvern::helm::Tint; ++Id)
		{
			const bool bDial=wyvern::helm::Rotary(Id);
			const TCHAR* Part=WyvernFaceplate ? (bDial ? TEXT("selector") : TEXT("tactile"))
				: (bDial ? TEXT("knob") : TEXT("key"));
			UStaticMeshComponent* Cap = Mount(WyvernConsole,Part);
			WyvernSwitches.Add(Cap);
			WyvernIndicators.Add(Cap ? WyvernMaterialInstance(Cap, WyvernMaterials[WyPanel]) : nullptr);
		}
		if (WyvernFaceplate)
		{
			// The repeater sits below the strip, out from under the
			// pilot's hand. Share the lens for exact colour and timing.
			const int32 Inputs[]={wyvern::helm::Start,wyvern::helm::Assist,wyvern::helm::Gear,wyvern::helm::Ramp};
			const EWyvernLight Lenses[]={WyDrive,WyLock,WyStarboard,WyAmber};
			for (int32 Slot=0; Slot<WyvernFaceplate->GetNumMaterials(); ++Slot)
			{
				const auto* Material=WyvernFaceplate->GetMaterial(Slot);
				if (!Material) { continue; }
				for (int32 I=0; I<UE_ARRAY_COUNT(Inputs); ++I)
				{
					if (Material->GetFName()==WyvernMaterials[Lenses[I]] && WyvernIndicators[Inputs[I]])
					{
						WyvernFaceplate->SetMaterial(Slot,WyvernIndicators[Inputs[I]]);
						break;
					}
				}
			}
		}
	}
	SpoilerDegrees = FVector2D::ZeroVector;
	if (HullGlassOverlay)
	{
		UMaterialInterface* Coat = bShell ? nullptr : FSpaceWyvernGlass::Coating();
		WyvernCanopy = WyvernMaterialInstance(HullGlassOverlay, TEXT("MI_Glass_CanopyClear"), Coat);
		if (Coat && WyvernCanopy) { WyvernGlass = MakeShared<FSpaceWyvernGlass>(); }
	}
	if (WyvernGlass && WyvernCanopy && HasMovingControls() &&
		WyvernGlass->Install(*WyvernCanopy,[this,&Mount](const TCHAR* Suffix) { return Mount(WyvernConsole,Suffix); }))
	{
		for (int32 Id = wyvern::helm::Tint; Id < wyvern::helm::Count; ++Id)
		{
			const bool bRight = wyvern::helm::Display(Id) == 1;
			WyvernSwitches.Add(WyvernGlass->Cap(bRight));
			WyvernIndicators.Add(WyvernGlass->Indicator(bRight));
		}
	}

	ServiceBody = Mount(Hull, TEXT("service_face"));
	ServiceDoor = Mount(Hull, TEXT("service_cover"));
	wyvern2::Repaint(ServiceBody);
	wyvern2::Repaint(ServiceDoor);
	if (!ServiceBody || !ServiceDoor)
	{
		RemoveWyvernPart(ServiceBody);
		RemoveWyvernPart(ServiceDoor);
	}
	else
	{
		ServiceLamps.Add(WyvernMaterialInstance(ServiceBody, WyvernMaterials[WyLock]));
		ServiceLamps.Add(WyvernMaterialInstance(ServiceBody, WyvernMaterials[WyAmber]));
		ServiceLamps.Add(WyvernMaterialInstance(ServiceBody, WyvernMaterials[WyLamp]));
		ServiceLamps.Add(WyvernMaterialInstance(ServiceDoor, WyvernMaterials[WyPanel]));
		// Soft under-lip task light on the open panel. Let the fitter read
		// both bays in the hull's shadow without lighting up the apron.
		ServiceWorkLight = NewObject<USpotLightComponent>(this);
		ServiceWorkLight->SetupAttachment(Hull);
		ServiceWorkLight->SetMobility(EComponentMobility::Movable);
		ServiceWorkLight->SetRelativeLocationAndRotation(FVector(325.,-302.,55.5),FVector(0.,.56,-.829).Rotation());
		ServiceWorkLight->SetLightColor(FLinearColor(1.f,.862f,.673f));
		ServiceWorkLight->SetIntensityUnits(ELightUnits::Lumens);
		ServiceWorkLight->SetIntensity(0.f);
		ServiceWorkLight->SetAttenuationRadius(FParse::Param(FCommandLine::Get(),TEXT("PriorRunningLights")) ? 118.f : 240.f);
		ServiceWorkLight->SetOuterConeAngle(80.f);
		ServiceWorkLight->SetInnerConeAngle(62.f);
		ServiceWorkLight->SetSourceRadius(11.f);
		ServiceWorkLight->SetSpecularScale(.31f);
		ServiceWorkLight->SetCastShadows(false);
		ServiceWorkLight->MaxDrawDistance = 1320.f;
		ServiceWorkLight->SetVisibility(false);
		ServiceWorkLight->RegisterComponent();
		// The moving door is below the original visibility hull once deployed.
		// A trigger extends the F-use region. Walking collision stays unchanged.
		ServiceQuery = NewObject<UBoxComponent>(this);
		ServiceQuery->SetupAttachment(Hull);
		ServiceQuery->SetMobility(EComponentMobility::Movable);
		ServiceQuery->SetCanEverAffectNavigation(false);
		ServiceQuery->SetGenerateOverlapEvents(false);
		ServiceQuery->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ServiceQuery->SetCollisionResponseToAllChannels(ECR_Ignore);
		ServiceQuery->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		FitServiceQuery(ServiceQuery, 0.0);
		ServiceQuery->RegisterComponent();
	}

	// The deployed ramp's local space includes its hinge and telescoping scale.
	// BuildParts tears down attached trim with the original walkable leaf.
	const FSpaceShipClass& Kind = Class();
	UStaticMeshComponent* RampTrim = nullptr;
	for (int32 Index = 0; Index < Kind.Parts.Num() && Index < Moving.Num(); ++Index)
	{
		if (Kind.Parts[Index].Mesh.EndsWith(TEXT("SM_wyvern_v7_ramp_main")))
		{
			// The armoured ramp is one piece with its trim; it only has to share the lamps' circuit.
			RampTrim = wyvern2::Armoured() ? Moving[Index].Get() : Mount(Moving[Index], TEXT("ramp"));
			wyvern2::Repaint(RampTrim);
			break;
		}
	}

	// Several material slots share one drive light. Reuse the instance, including
	// on the V7 throat underneath the new sleeve. Materials vary per ship.
	WyvernLights.SetNum(WyCount);
	int32 LampCount = 0;
	const int32 Slots = Hull->GetNumMaterials();
	for (int32 Index = 0; Index < Slots; ++Index)
	{
		const UMaterialInterface* Look = Hull->GetMaterial(Index);
		if (!Look)
		{
			continue;
		}
		for (int32 Id = 0; Id < WyCount; ++Id)
		{
			if (Look->GetFName() == WyvernMaterials[Id])
			{
				if (!WyvernLights[Id])
				{
					WyvernLights[Id] = Hull->CreateDynamicMaterialInstance(Index);
					++LampCount;
				}
				else
				{
					Hull->SetMaterial(Index, WyvernLights[Id]);
				}
				break;
			}
		}
	}
	// The tread and inclinometer are separate moving meshes but share the
	// door's electrical circuit and the console's backlight respectively.
	const auto Couple = [this](UStaticMeshComponent* Part, const EWyvernLight LightId)
	{
		if (!Part || !WyvernLights[LightId]) { return; }
		for (int32 Index = 0; Index < Part->GetNumMaterials(); ++Index)
		{
			const auto* Mat = Part->GetMaterial(Index);
			if (Mat && Mat->GetFName() == WyvernMaterials[LightId]) { Part->SetMaterial(Index,WyvernLights[LightId]); }
		}
	};
	Couple(RampTrim, WyLamp);
	Couple(WyvernBank, WyPanel);
	if (WyvernNavigator)
	{
		for (auto* Part : {WyvernNavigator->Chair(),WyvernNavigator->Tablet(),WyvernNavigator->Desk()})
		{
			Couple(Part,WyPanel);
			Couple(Part,WyAmber);
			Couple(Part,WyLock);
		}
	}
	if (!bShell && !wyvern2::Chosen())      // (the first hull's radiators, gates and vanes; the second has its own shape there)
	{
		WyvernAero = FSpaceWyvernAero::Build(*Hull,*WyvernConsole,LoadWyvernPart,WyvernAttitude.IsValid());
		if (WyvernAero.IsValid())
		{
			Couple(WyvernAero->Foils(),WyPort);
			Couple(WyvernAero->Foils(),WyStarboard);
			Couple(WyvernAero->PressureSkin(),WyLamp);
			Couple(WyvernAero->PressureSkin(),WyDrive);
		}
	}
	if (wyvern2::Calm())
	{
		// No orange inside: the small lamps of the rooms shine in the warm white of the light lines.
		if (WyvernLights[WyAmber]) { WyvernLights[WyAmber]->SetVectorParameterValue(TEXT("EmissiveColor"), wyvern2::WarmWhite); }
		// (Cold, what glows in the nozzles is dark metal, not a blue plate.)
		if (WyvernLights[WyDrive]) { WyvernLights[WyDrive]->SetScalarParameterValue(TEXT("BaseColorScale"), .035f); }
	}
	WyvernFinish = FSpaceWyvernFinish::Build(*this);
	WyvernLightMask = INDEX_NONE;
	WyvernCoreGlow = -1.f;
	TickWyvern(0.0);
	UE_LOG(LogTemp, Log, TEXT("[Wyvern] V7 refit active, slots=%d lamps=%d/%d spoilers=%d ramp=%d service=%d canopy=%d grips=%d controls=%d"),
		Slots, LampCount, static_cast<int32>(WyCount), (PortSpoiler && StarboardSpoiler) ? 2 : 0, RampTrim ? 1 : 0,
		HasServiceHatch() ? 1 : 0, WyvernCanopy ? 1 : 0, HasMovingControls() ? 1 : 0, WyvernSwitches.Num());
}

void ASpaceShip::SetRapidCooling(bool bActive)
{
	if (!bWyvernRefit || bShell || !HasPilot() || Induction.Rapid==bActive) { return; }
	if (bActive && (!IsPowerPlantOnline() || !IsEnginesOnline() || IsWrecked()))
	{
		Say(TEXT("RAPID COOLING REQUIRES ENGINE POWER"));
		return;
	}
	Induction.Rapid = bActive;
	RefreshCockpitMfdTelemetry();
	Say(bActive ? TEXT("RAPID COOLING   BOOST LIMITED TO 82%") : TEXT("AUTO COOLING   FULL BOOST AVAILABLE"));
}

void ASpaceShip::TickWyvern(const double Dt)
{
	const bool bDeckLights = LandingLampsOn() || (bLanded && CabinLights!=0 && !IsRampShut());
	if (WyvernLanding.IsValid())
	{
		WyvernLanding->Fit(*this,Planet,Dt,bLanded,FMath::Min(GroundGapM,DeckGapM),
			bPowerPlantOnline && !IsWrecked(),bDeckLights || bGearFloodsWant);
		if (FMath::Abs(RampSagDeg-WyvernLanding->RampDeg())>.002)
		{
			RampSagDeg = WyvernLanding->RampDeg();
			if (!IsRampShut()) { PlaceParts(); }
		}
	}
	const double Axial = !bAutoLand && !bCruise ? Flight.AxialLoad : ThrustNow;
	const auto Supply = spaceflight::vane::ReadSupply(Axial+(bCruise ? .4 : .0),
		FVector::DotProduct(VelocityCm,GetActorForwardVector())*.01,Flight.Density,Flight.Boost,EngineSpoolAlpha,
		Flight.Braking,!bDecoupled || bAutoLand || bCruise);
	if (!bShell)
	{
		spaceflight::induction::Command Cooling;
		Cooling.Online = Planet && bPowerPlantOnline && bEnginesOnline && !IsWrecked();
		Cooling.Landed = bLanded;
		Cooling.Docking = !IsRampShut() || Clearance<44. || (GearNow>.01 && Clearance<110.);
		Cooling.InTunnel = WarpAmount()>.0;
		Cooling.AxialMps = FVector::DotProduct(VelocityCm,GetActorForwardVector())*.01-Flight.WindMps.x;
		Cooling.Demand = Supply.Flow;
		Cooling.Spool = EngineSpoolAlpha;
		Cooling.Boost = Supply.Boost;
		Cooling.Core = ShipCoreHeat;
		Cooling.Vent = HeatVentClock>.0;
		Cooling.RudderRad = TurnRate.Z;
		Cooling.BendRad = FVector2D(TurnRate.Y,TurnRate.Z).Size();
		if (Planet && Planet->Visual().bHasWater)
		{
			Cooling.Humidity = WyvernGlass ? WyvernGlass->Moisture() : .54;
			Cooling.Ice = WyvernGlass ? WyvernGlass->Air.Solid : 0.;
		}
		if (!Cooling.Online || !HasPilot()) { Induction.Rapid=false; }
		Induction.Tick(Dt,Cooling,EdgeHeat);
	}
	TickWyvernSound(Dt);
	if (WyvernLift.IsValid() || WyvernAero.IsValid())
	{
		FSpaceWyvernLift::FCommand Actuators;
		Actuators.Planet = Planet;
		Actuators.VelocityCm = VelocityCm;
		Actuators.Density = Flight.Density;
		Actuators.Height = FMath::Min(GroundGapM,DeckGapM) + StandM();
		Actuators.Gear = GearNow;
		Actuators.bDeck = DeckGapM<31. && DeckGapM<GroundGapM+.75;
		Actuators.bLanded = bLanded;
		Actuators.bService = bDeckLights && bPowerPlantOnline && !IsWrecked();
		Actuators.bReady = HasPilot() && IsRampShut();
		Actuators.bBrake = Flight.Braking;
		Actuators.bAssisted = !bDecoupled || bAutoLand;
		Actuators.Spool = !IsWrecked() && !bCruise && WarpAmount()<=0. ? EngineSpoolAlpha : 0.;
		Actuators.Boost = Supply.Boost;
		if (bPowerPlantOnline && bEnginesOnline && !IsWrecked() && !bLanded)
		{
			Actuators.MainDrive = Supply.Flow;
		}
		if (WyvernAero.IsValid())
		{
			spaceflight::vane::Command Drive;
			Drive.Demand = Actuators.MainDrive;
			Drive.YawRad = TurnRate.Z;
			Drive.Spool = bPowerPlantOnline && bEnginesOnline && !IsWrecked() && WarpAmount()<=0. ? EngineSpoolAlpha : 0.;
			Drive.Density = Actuators.Density;
			Drive.Boost = Actuators.Boost;
			Drive.Braking = Actuators.bBrake;
			Drive.Ready = Actuators.bReady;
			Drive.Landed = bLanded;
			WyvernAero->Tick(*this,Drive,Dt);
			Actuators.Vanes = &WyvernAero->Drives();
			if (WyvernAero->PressureSkin()) { Actuators.Induction = &Induction; }
		}
		Actuators.bDirect = true;
		if (WyvernLift.IsValid()) { WyvernLift->Tick(Dt,Actuators); }
	}
	if (WyvernCabin.IsValid())
	{
		WyvernCabin->Tick(Dt, ResolveMfdViewerWorldCm());
	}
	if (WyvernNavigator && WyvernNavigator->HasReader())
	{
		YieldPilotAisle(Dt);
		WyvernNavigator->Tick(Dt, ResolveMfdViewerWorldCm());
	}
	if (ServiceDoor)
	{
		TickServiceHatch(Dt);
	}
	if (HasMovingControls())
	{
		if (WyvernTransfer)
		{
			WyvernTransfer->Position(bMovingChair);
			WyvernTransfer->Illuminate(*this,Dt);
		}
		TickWyvernHelm(Dt);
	}
	const bool bPower = bPowerPlantOnline && !IsWrecked();
	const bool bNav = bPower && bNavLightsWant;
	const bool bCargo = !IsRampShut();
	const bool bLighting = bPower && (bLampsShown || bForwardBeamShown);
	const bool bInterior = bPower && CabinLights != 0;
	const bool bLamp = bLighting || (bInterior && bCargo);
	const auto SetGlow = [this](const EWyvernLight Index, const float Glow)
	{
		static const FName Strength(TEXT("EmissiveStrength"));
		if (UMaterialInstanceDynamic* Material = WyvernLights[Index])
		{
			Material->SetScalarParameterValue(Strength, Glow);
		}
	};
	// No repeated material updates for parked ships or unchanged states.
	const bool bInside = Pilot ? ThirdPersonCameraBlend01 < 0.32f : WyvernCanopy && IsInCabin(ResolveMfdViewerWorldCm());
	if (WyvernEntry.IsValid()) { WyvernEntry->Tick(*this,Dt,bInside); }
	if (WyvernGlass.IsValid() && WyvernCanopy) { WyvernGlass->Tick(*this,*WyvernCanopy,Dt,bInside); }
	if (WyvernFinish.IsValid()) { WyvernFinish->Tick(*this,Dt); }
	// Lamps seen from outside by day are run up with the ones that really light the ramp, or they look like cream paint.
	const int32 Day = !bInside && WyvernCabin.IsValid() ? FMath::RoundToInt(4.*WyvernCabin->Daylight()) : 0;
	const int32 Mask = (bPower ? 1 : 0) | (bNav ? 2 : 0) | (bCargo ? 4 : 0) | (bLamp ? 8 : 0) | (bInterior ? 16 : 0)
		| (bInside ? 32 : 0) | (Day << 6);
	if (Mask != WyvernLightMask)
	{
		// Older packs keep their adjustable tint on the shared glass parent.
		if (!WyvernGlass.IsValid() && WyvernCanopy && (WyvernLightMask == INDEX_NONE || ((WyvernLightMask ^ Mask) & 32) != 0))
		{
			WyvernCanopy->SetVectorParameterValue(TEXT("GlassTint"), bInside
				? FLinearColor(.96f, .98f, 1.f) : FLinearColor(.026f, .087f, .134f));
			WyvernCanopy->SetScalarParameterValue(TEXT("BaseOpacity"), bInside ? .04f : .084f);
			WyvernCanopy->SetScalarParameterValue(TEXT("FresnelOpacity"), bInside ? .12f : .29f);
			WyvernCanopy->SetScalarParameterValue(TEXT("Specular"), bInside ? .35f : .48f);
			WyvernCanopy->SetScalarParameterValue(TEXT("Roughness"), bInside ? .02f : .058f);
		}
		WyvernLightMask = Mask;
		// Match physical daytime exposure. The cockpit panels peak at 9500
		// cd/m². Small signals can carry colour well below that luminance.
		// (Seen from outside in the sun, on the ground or in space, her running lights keep up with it: at night's strength they were not there.)
		static const bool bPriorRunning = FParse::Param(FCommandLine::Get(), TEXT("PriorRunningLights"));
		const float Sunlit = bPriorRunning ? 0.f : .25f*Day;
		SetGlow(WyPort, bNav ? FMath::Lerp(3420.f, 16000.f, Sunlit) : 0.f);
		SetGlow(WyStarboard, bNav ? FMath::Lerp(2950.f, 14000.f, Sunlit) : 0.f);
		// (In the plain rooms the lamps' faces are weaker and their light is stronger, so one sees the room and not the lamps.)
		SetGlow(WyLamp, bLamp ? FMath::Lerp(wyvern2::Calm() ? 850.f : 1780.f, 15000.f, .25f*Day) : bNav ? (bPriorRunning || bInside ? 185.f : FMath::Lerp(420.f, 8000.f, Sunlit)) : 0.f);
		SetGlow(WyPanel, bInterior || bNav ? 745.f : 0.f);
		SetGlow(WyLock, bPower && !bCargo && (bNav || bInterior) ? 1440.f : 0.f);
		SetGlow(WyAmber, bPower && bCargo && (bNav || bInterior) ? 2420.f : 0.f);
	}
	const double Drive = bPower && bEnginesOnline ? EngineSpoolAlpha : 0.0;
	const float Core = static_cast<float>(Drive * (bLanded ? (Pilot && !bCargo ? 396. : 0.)
		: 1830. + 3840. * Axial + 5240. * Supply.Boost));
	if (FMath::Abs(Core - WyvernCoreGlow) > 12.f || (Core == 0.f && WyvernCoreGlow != 0.f))
	{
		SetGlow(WyDrive, Core);
		WyvernCoreGlow = Core;
	}

	// Roll into the low wing by spoiling lift on that side. Symmetric spoilers
	// extend under braking in atmosphere. At zero airspeed both fold flush.
	const double Flow = bPower && !bLanded ? Flight.Wing : 0.0;
	const double Drag = Flight.Braking ? 35.0 : 0.0;
	const double Bank = FMath::Clamp(TurnRate.X * 12.0, -17.0, 17.0);
	MoveWyvernSpoiler(PortSpoiler, SpoilerDegrees.X, -1.0, Flow * (Drag + FMath::Max(Bank, 0.0)), Dt);
	MoveWyvernSpoiler(StarboardSpoiler, SpoilerDegrees.Y, 1.0, Flow * (Drag + FMath::Max(-Bank, 0.0)), Dt);
}

void ASpaceShip::DrawWyvernDrive(ASpaceEffects& Effects) const
{
	if (WyvernLift.IsValid() && WyvernLift->HasExhaust()) { return; }
	const double Axial = !bAutoLand && !bCruise ? Flight.AxialLoad : ThrustNow;
	const double Demand = FMath::Clamp(Axial+(bCruise ? .4 : .0),.0,1.);
	const auto Supply = spaceflight::vane::ReadSupply(Demand,
		FVector::DotProduct(VelocityCm,GetActorForwardVector())*.01,Flight.Density,Flight.Boost,EngineSpoolAlpha,
		Flight.Braking,!bDecoupled || bAutoLand || bCruise);
	const double Burn = Supply.Boost;
	const double Level = Supply.Flow;
	if (Level<.022) { return; }
	const FLinearColor Tint = FSpaceSeatLevel::Afar()*FMath::Lerp(FLinearColor(7200.f, 56500.f, 111000.f),
		FLinearColor(46000.f, 107000.f, 184000.f), static_cast<float>(Burn));
	for (const FVector4& Nozzle : Class().NozzlesM)
	{
		const bool bMain = Nozzle.W > 0.5;
		if (bMain && WyvernAero.IsValid())
		{
			const auto& Jet = WyvernAero->Drives().Jets[Nozzle.Y>0. ? 1 : 0];
			const FVector ExitM(Jet.MouthXM(),Nozzle.Y,spaceflight::vane::PivotZM);
			Effects.Plume(FromShipM(ExitM),-GetActorForwardVector(),Jet.RadiusM()*100.,Jet.Level,Tint);
			continue;
		}
		const FVector Mouth = FromShipM(FVector(bMain ? (wyvern2::Chosen() ? -9.66 : -9.845) : (wyvern2::Chosen() ? -7.70 : -7.91), Nozzle.Y, Nozzle.Z));
		const double RadiusCm = Nozzle.W * (72.0 + 13.0 * Demand + 13.0 * Burn);
		Effects.Plume(Mouth, -GetActorForwardVector(), RadiusCm, Level, Tint);
	}
}


void ASpaceShip::ResetServiceHatch()
{
	FSpaceWyvernFitter::Cancel(*this);
	ServiceIndicators = INDEX_NONE;
	bServiceOpen = false;
	ServiceAlpha = 0.0;
	if (bMendingAtServiceHatch)
	{
		bMendingAtServiceHatch = false;
		bMending = false;
	}
	if (ServiceDoor)
	{
		ServiceDoor->SetRelativeLocation(FVector::ZeroVector);
		FitServiceQuery(ServiceQuery, 0.0);
		TickServiceHatch(0.0);
	}
}

bool ASpaceShip::PickServiceHatch(const FVector& LocalEyeM, const FVector& LocalDir, FSpaceFault& Out) const
{
	if (!ServiceDoor || !bLanded || Pilot || bShell || IsHidden() || IsWrecked())
	{
		return false;
	}
	const wyvern::Target Part = wyvern::ServiceTarget(
		{LocalEyeM.X, LocalEyeM.Y, LocalEyeM.Z}, {LocalDir.X, LocalDir.Y, LocalDir.Z}, ServiceAlpha);
	if (Part == wyvern::Target::None)
	{
		return false;
	}
	Out = FSpaceFault();
	if (Part == wyvern::Target::Cover || !bServiceOpen)
	{
		return true;
	}
	const bool bComputer = Part == wyvern::Target::Avionics;
	const int32 Index = Systems.BayOf(bComputer ? ESpaceBay::Avionics : ESpaceBay::Cooler);
	if (Systems.Bays().IsValidIndex(Index) && Systems.Bays()[Index].IsFitted())
	{
		const FSpaceBay& Bay = Systems.Bays()[Index];
		Out.Index = Index;
		Out.Name = Bay.Name;
		Out.Health = Bay.Health;
		Out.AtM = FVector(bComputer ? 3.607 : 2.893, -2.79, 0.15);
		Out.StandM = FVector(Out.AtM.X, -4.1, -Class().GearM);
	}
	return true;
}

bool ASpaceShip::GroundWash(FGroundWash& Out) const
{
	Out = FGroundWash{};
	if (!Planet || bLanded || !WyvernLift || IsHidden() || IsWrecked() || !bPowerPlantOnline || !bEnginesOnline
		|| bCruise || Jump!=EJump::None) { return false; }
	const auto* Sample = WyvernLift->GroundInfluence(Planet.Get());
	if (!Sample) { return false; }
	const auto ToEngine = [](const planet::Vec3d& V){ return FVector(V.x,V.y,V.z); };
	// An origin shift between the producer and a consumer must never
	// leave a long streak at the previous planetary position.
	if (FVector::DistSquared(GetActorLocation(),ToEngine(Sample->Centre)*100.)>3000.*3000.) { return false; }
	static_assert(spaceflight::lift::Wells==UE_ARRAY_COUNT(Out.JetsCm));
	for (int32 I=0; I<spaceflight::lift::Wells; ++I)
	{
		Out.JetsCm[I] = ToEngine(Sample->Jets[I])*100.;
		Out.Strength[I] = static_cast<float>(Sample->Strength[I]);
	}
	Out.Up = ToEngine(Sample->Up);
	Out.WindMps = ToEngine(Sample->Wind);
	Out.RadiusM = static_cast<float>(Sample->RadiusM);
	return true;
}

void ASpaceShip::ToggleServiceHatch()
{
	bServiceOpen = !bServiceOpen;
	SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ShipHydraulicActuate,
		FromShipM(FVector(3.25, -2.79, .15)), 0.52f, bServiceOpen ? 1.28f : 1.41f);
}

void ASpaceShip::TickServiceHatch(const double Dt)
{
	const bool bAccessible = bLanded && !Pilot && !bShell && !IsHidden() && !IsWrecked();
	if (!bAccessible)
	{
		bServiceOpen = false;
	}
	if (!bServiceOpen && bMendingAtServiceHatch)
	{
		bMending = false;
		bMendingAtServiceHatch = false;
	}
	const double Before = ServiceAlpha;
	ServiceAlpha = FMath::Clamp(ServiceAlpha + Dt * (bServiceOpen ? 1.19 : -1.5), 0.0, 1.0);
	if (ServiceAlpha != Before)
	{
		const planet::Vec3d OffsetM = wyvern::CoverTravel(ServiceAlpha);
		ServiceDoor->SetRelativeLocation(FVector(OffsetM.x, OffsetM.y, OffsetM.z) * 100.0);
		FitServiceQuery(ServiceQuery, -100.0 * OffsetM.z);
		if (ServiceAlpha == 1.0 || ServiceAlpha == 0.0)
		{
			SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ElevatorLatch,
				FromShipM(FVector(3.25, -2.79, .15 + OffsetM.z)), 0.43f, 1.12f);
		}
	}
	if (GroundCheck.IsValid()) { FSpaceWyvernFitter::Tick(*this,Dt); }
	if (ServiceWorkLight)
	{
		// A low pool over the closed service plate remains legible under
		// the wing while parked. Only the deployed drawer gets task light.
		const bool bParked = bLanded && !bShell && !IsHidden() && !IsWrecked() && bPowerPlantOnline;
		// (Its lamp hangs over the bay, in the shadow of the cowl: by day it has the sun beside it to keep up with.)
		static const bool bPriorCourtesy = FParse::Param(FCommandLine::Get(), TEXT("PriorRunningLights"));
		const float High = !bPriorCourtesy && WyvernCabin.IsValid() ? static_cast<float>(FMath::RoundToInt(4.*WyvernCabin->Daylight()))*.25f : 0.f;
		const float Courtesy = bParked && (CabinLights==1 || bNavLightsWant) ? FMath::Lerp(3960.f, 30000.f, High) : 0.f;
		const float Open = bAccessible ? FMath::SmoothStep(.17f,.51f,static_cast<float>(ServiceAlpha)) : 0.f;
		const float WorkLumens = FMath::Lerp(Courtesy,95000.f,Open)*FSpaceWyvernWorkLight::Gain();
		if (ServiceWorkLight->IsVisible() != (WorkLumens>0.f)) { ServiceWorkLight->SetVisibility(WorkLumens>0.f); }
		if (WorkLumens>0.f && ServiceWorkLight->Intensity != WorkLumens) { ServiceWorkLight->SetIntensity(WorkLumens); }
	}
	const bool bOpen = ServiceAlpha > 0.0;
	const bool bBeacon = bAccessible && (bOpen || (bPowerPlantOnline && (CabinLights != 0 || bNavLightsWant)));
	const int32 Computer = bOpen ? FSpaceWyvernFitter::Lamp(*this,ESpaceBay::Avionics) : 0;
	const int32 Cooler = bOpen ? FSpaceWyvernFitter::Lamp(*this,ESpaceBay::Cooler) : 0;
	const int32 TestLight = FSpaceWyvernFitter::Checking(*this);
	const int32 Indicators = Computer | (Cooler << 2) | (bAccessible ? 16 : 0) | (bBeacon ? 32 : 0) | (bOpen ? 64 : 0)
		| ((TestLight+1)<<7);
	if (Indicators == ServiceIndicators)
	{
		return;
	}
	ServiceIndicators = Indicators;
	const ECollisionEnabled::Type Mode = bAccessible ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision;
	if (ServiceQuery->GetCollisionEnabled() != Mode)
	{
		ServiceQuery->SetCollisionEnabled(Mode);
	}
	const auto Signal = [this](const int32 Slot, const FLinearColor Color, const float Level)
	{
		if (UMaterialInstanceDynamic* Lamp = ServiceLamps[Slot])
		{
			static const FName TintName(TEXT("EmissiveColor"));
			static const FName GlowName(TEXT("EmissiveStrength"));
			Lamp->SetVectorParameterValue(TintName, Color);
			Lamp->SetScalarParameterValue(GlowName, Level);
		}
	};
	const FLinearColor Colors[] = {
		FLinearColor::Black, FLinearColor(1.f, .034f, .01f), FLinearColor(1.f, .264f, .027f),
		FLinearColor(.065f, 1.f, .425f)
	};
	Signal(0, Colors[Computer], Computer ? (TestLight==0 ? 4620.f : 970.f) : 0.f);
	Signal(1, Colors[Cooler], Cooler ? (TestLight==1 ? 4620.f : 970.f) : 0.f);
	Signal(2, FLinearColor(1.f, .77f, .44f), bOpen ? 1620.f : 0.f);
	Signal(3, FLinearColor(.22f, .83f, 1.f), bBeacon ? 814.f : 0.f);
}

