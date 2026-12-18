#include "SpaceGroundPressure.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceWyvernLanding.h"

namespace GroundPressure
{
	static const FName High(TEXT("PressHigh"));
	static const FName Low(TEXT("PressLow"));
	static const FName Up(TEXT("PressUp"));
	static const FName Spots[] = {TEXT("PressA"),TEXT("PressB"),TEXT("PressC"),TEXT("PressD")};
	static const FName LandingHigh(TEXT("LandingHigh"));
	static const FName LandingLow(TEXT("LandingLow"));
	static const FName LandingUp(TEXT("LandingUp"));
	static const FName LandingX(TEXT("LandingX"));
	static const FName LandingPads[] = {TEXT("LandingA"),TEXT("LandingB"),TEXT("LandingC"),TEXT("LandingToe")};
	static const FName Ankles[] = {TEXT("foot_l"), TEXT("foot_r")};

	static FLinearColor Encode(const FVector& V, double Alpha)
	{
		return FLinearColor(float(V.X), float(V.Y), float(V.Z), float(Alpha));
	}

	// A sole follows the sprung ankle and local grade. The hard contact
	// field stays live while the pilot walks around the stationary ship.
	static int32 Landing(UMaterialParameterCollectionInstance& Values, const ASpaceShip& Ship,
		const FSpaceWyvernLanding& Rig, int32 Prior)
	{
		using namespace spaceflight::leg;
		static_assert(UE_ARRAY_COUNT(LandingPads)==Count+1);
		FLinearColor Pads[Count+1];
		int32 Loaded = 0;
		for (int32 I=0; I<Count; ++I)
		{
			const auto& Leg = Rig.Position(I);
			const double Contact = 1.-FMath::SmoothStep(.024,.35,FMath::Abs(Leg.Residual));
			Pads[I] = Encode(Ship.ToShipM(Rig.SoleCm(I))*100.,Contact);
			Loaded += Contact > .001;
		}
		// The boarding trigger lies behind the end of the physical
		// tread. Rotate the lip about its hinge using the fitted slope.
		const double Angle = FMath::DegreesToRadians(Rig.RampDeg());
		const double X = RampToeM.x-RampHingeX;
		const FVector Toe(RampHingeX+X*FMath::Cos(Angle)-RampToeM.z*FMath::Sin(Angle),
			0., X*FMath::Sin(Angle)+RampToeM.z*FMath::Cos(Angle));
		const double Ramp = Ship.IsLanded() && FMath::Abs(Rig.ToeHeightM()) < .85 ?
			FMath::SmoothStep(.83,1.,Ship.RampState()) : 0.;
		Pads[Count] = Encode(Toe*100.,Ramp);
		Loaded += Ramp > .001;
		if (!Loaded)
		{
			if (Prior) { Values.SetVectorParameterValue(LandingHigh,FLinearColor::Transparent); }
			return 0;
		}
		const FVector Pivot = Ship.GetActorLocation();
		const FVector Coarse = FVector(FVector3f(Pivot));
		bool bSet = true;
		for (int32 I=0; I<=Count; ++I) { bSet &= Values.SetVectorParameterValue(LandingPads[I],Pads[I]); }
		bSet &= Values.SetVectorParameterValue(LandingX,Encode(Ship.GetActorForwardVector(),Rig.Position(0).Scale));
		bSet &= Values.SetVectorParameterValue(LandingUp,Encode(Ship.GetActorUpVector(),0.));
		bSet &= Values.SetVectorParameterValue(LandingLow,Encode(Pivot-Coarse,0.));
		bSet &= Values.SetVectorParameterValue(LandingHigh,Encode(Coarse,1390.));
		return bSet ? Loaded : 0;
	}
}

void FSpaceGroundPressure::Update(UWorld& World, const APlanetActor* Planet, const ASpaceCharacter* Walker,
	const ASpaceShip* Ship, const FVector& Eye, double Dt)
{
	static const bool bSkip = FParse::Param(FCommandLine::Get(), TEXT("NoGroundPressure"));
	if (bSkip || bMissing) { return; }
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceStemPressure);
	const bool bAvailable = Planet && Planet->HasFlexibleGroundcover();
	const bool bOnFoot = bAvailable && Walker && !Walker->IsHidden() && !Walker->IsRiding() &&
		!Walker->IsAboard() && !Walker->IsDown() && Walker->GetCharacterMovement()->IsMovingOnGround() &&
		FVector::DistSquared(Eye, Walker->GetActorLocation()) < FMath::Square(3400.);
	ASpaceShip::FGroundWash Wash;
	const bool bHover = bAvailable && Ship && FVector::DistSquared(Eye,Ship->GetActorLocation()) <
		FMath::Square(10800.) && Ship->GroundWash(Wash) && Wash.RadiusM > .1f;
	const int32 Next = bHover ? 1 : bOnFoot ? -1 : 0;
	const FSpaceWyvernLanding* Rig = bAvailable && Ship && !Ship->IsHidden() && Ship->GearState()>.94 &&
		FVector::DistSquared(Eye,Ship->GetActorLocation()) < FMath::Square(5100.) ? Ship->LandingEquipment() : nullptr;
	if (Next == 0 && Kind == 0 && !Rig && !Contacts) { return; }
	const FTransform Frame = Planet ? Planet->GetActorTransform() : FTransform::Identity;
	const bool bJump = !bAvailable || Planet != LastPlanet.Get() || Dt > .5 ||
		(Kind != 0 && FVector::DistSquared(Eye,Frame.TransformPosition(Centre)) > FMath::Square(11900.));
	if (bJump || (Next != 0 && Next != Kind))
	{
		for (auto& Point : Pulses) { Point.Gain = 0.; }
		Kind = Next;
	}
	LastPlanet = Planet;
	const double Rebound = FMath::Exp(-FMath::Clamp(Dt,0.,.5) * (Kind > 0 ? 5.6 : 4.1));
	if (bHover)
	{
		FVector Pivot = FVector::ZeroVector;
		for (const FVector& Jet : Wash.JetsCm) { Pivot += Jet * .25; }
		Centre = Frame.InverseTransformPosition(Pivot);
		Normal = Frame.InverseTransformVectorNoScale(Wash.Up);
		Radius = Wash.RadiusM * 100.;
		for (int32 I = 0; I < 4; ++I)
		{
			auto& Point = Pulses[I];
			Point.At = Frame.InverseTransformPosition(Wash.JetsCm[I]);
			const double Target = FMath::Clamp(double(Wash.Strength[I]),0.,1.);
			Point.Gain = FMath::Lerp(Point.Gain,Target,1.-FMath::Exp(-Dt*(Target > Point.Gain ? 19. : 9.)));
		}
	}
	else if (bOnFoot)
	{
		const FVector Up = Walker->GetActorUpVector();
		const FVector Floor = Walker->GetActorLocation() - Up * Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector FloorLocal = Frame.InverseTransformPosition(Floor);
		if (FVector::DistSquared(FloorLocal,Centre) > 275.*275.)
		{
			for (auto& Point : Pulses) { Point.Gain = 0.; }
		}
		Centre = FloorLocal;
		Normal = Frame.InverseTransformVectorNoScale(Up);
		Radius = 42.;
		const auto* Mesh = Walker->GetMesh();
		for (int32 I = 0; I < 2; ++I)
		{
			auto& Foot = Pulses[I];
			auto& Trail = Pulses[I+2];
			const FVector Bone = Mesh ? Mesh->GetSocketLocation(GroundPressure::Ankles[I]) : Floor;
			const FVector Offset = Bone - Floor;
			const bool bGood = Offset.SizeSquared() < 96.*96. && Offset.Dot(Up) < 68.;
			const FVector Flat = bGood ? FVector::VectorPlaneProject(Offset, Up) :
				Walker->GetActorRightVector() * (I ? 13. : -13.);
			const FVector Step = Frame.InverseTransformPosition(Floor + Flat);
			// Leave a short-lived imprint when the foot lifts or moves
			// clear. Decay it independently of the next footfall.
			Trail.Gain *= Rebound;
			if (Foot.Gain > .44 && (FVector::DistSquared(Step,Foot.At) > 14.*14. ||
				(Trail.Gain < .24 && FVector::DistSquared(Step,Trail.At) > 23.*23.)))
			{
				Trail = Foot;
				Trail.Gain *= .74;
			}
			Foot.At = Step;
			const double Load = bGood ? 1. - FMath::SmoothStep(11.,43.,Offset.Dot(Up)) : .68;
			Foot.Gain = FMath::Lerp(Foot.Gain,Load,1.-FMath::Exp(-Dt*(Load > Foot.Gain ? 23. : 11.)));
		}
	}
	else
	{
		for (auto& Point : Pulses) { Point.Gain *= Rebound; }
	}
	Peak = 0.;
	for (const auto& Point : Pulses) { Peak = FMath::Max(Peak,Point.Gain); }
	if (Peak < .004 && !Next) { Kind = 0; Peak = 0.; }
	if (!Pressure.IsValid())
	{
		const TCHAR* Package = TEXT("/Game/Planet/Weather/MPC_GroundPressure");
		if (FPackageName::DoesPackageExist(Package))
		{
			Pressure = LoadObject<UMaterialParameterCollection>(nullptr,
				TEXT("/Game/Planet/Weather/MPC_GroundPressure.MPC_GroundPressure"));
		}
		if (!Pressure.IsValid())
		{
			bMissing = true;
			UE_LOG(LogTemp, Display, TEXT("[cover] No ground pressure collection"));
			return;
		}
	}
	auto* Values = World.GetParameterCollectionInstance(Pressure.Get());
	if (!Values) { return; }
	if (Rig) { Contacts = GroundPressure::Landing(*Values,*Ship,*Rig,Contacts); }
	else if (Contacts)
	{
		Values->SetVectorParameterValue(GroundPressure::LandingHigh,FLinearColor::Transparent);
		Contacts = 0;
	}
	if (Kind == 0)
	{
		Values->SetVectorParameterValue(GroundPressure::High, FLinearColor::Transparent);
		return;
	}

	// Pack an absolute double origin as a pair of float vectors. Subtract
	// the camera in that frame before comparing centimetre-scale impulses.
	const FVector Origin = Frame.TransformPosition(Centre);
	const FVector High = FVector(FVector3f(Origin));
	const double Vertical = Kind > 0 ? FMath::Max(185., Radius * .62) : 121.;
	double Extent = 0.;
	bool bSet = true;
	for (int32 I=0; I<4; ++I)
	{
		const auto& Point = Pulses[I];
		const FVector Offset = Point.Gain > .003 ? Frame.TransformVector(Point.At-Centre) : FVector::ZeroVector;
		Extent = FMath::Max(Extent, Offset.Size());
		bSet &= Values->SetVectorParameterValue(GroundPressure::Spots[I], GroundPressure::Encode(Offset,Point.Gain));
	}
	bSet &= Values->SetVectorParameterValue(GroundPressure::Up,
		GroundPressure::Encode(Frame.TransformVectorNoScale(Normal),Vertical));
	bSet &= Values->SetVectorParameterValue(GroundPressure::Low,
		GroundPressure::Encode(Origin-High,Extent+Radius+Vertical));
	bSet &= Values->SetVectorParameterValue(GroundPressure::High, GroundPressure::Encode(High,Kind*Radius));
	if (bSet) { ++Writes; }
}
