#include "SpaceShip.h"

#include "SpaceBattle.h"
#include "SpaceShipReturn.h"

namespace
{
	FQuat BerthFrame(const ASpaceShip::FPad& Pad)
	{
		return FRotationMatrix::MakeFromZX(Pad.Up, Pad.Nose).ToQuat();
	}

	planet::Vec3d BerthAxes(const FQuat& PadOrientation, const FVector& ValueCm)
	{
		const FVector M = PadOrientation.UnrotateVector(ValueCm) * .01;
		return {M.X, M.Y, M.Z};
	}
}

spaceflight::landing::Reading ASpaceShip::ReadPad(const FPad& Pad) const
{
	spaceflight::landing::Reading Reading;
	const FSpaceShipClass& Kind = Class();
	const FQuat PadOrientation = BerthFrame(Pad);
	const FVector Nose = PadOrientation.UnrotateVector(GetActorForwardVector());
	Reading.PositionM = BerthAxes(PadOrientation, GetActorLocation() - Pad.CentreCm);
	Reading.PositionM.z -= Kind.GearM;
	Reading.VelocityMps = BerthAxes(PadOrientation, VelocityCm);
	Reading.YawRad = FMath::Atan2(Nose.Y, Nose.X);
	Reading.UpDot = FVector::DotProduct(GetActorUpVector(), Pad.Up);
	Reading.TopMps = TopSpeedMps();
	Reading.Power = EnginePower() * (.8 + .1 * Power[Engines]);
	Reading.ClearM = Pad.ClearM;
	Reading.SpanM = Pad.SizeM;
	Reading.RoofM = Kind.HullMiddleM.Z + Kind.HullHalfM.Z + Kind.GearM;
	Reading.WidthM = FMath::Max(Kind.HullHalfM.X, Kind.HullHalfM.Y) * 2.;
	Reading.GearDown = !HasMovingGear() || IsGearDown();
	Reading.OnGround = bLanded;
	return Reading;
}

const ASpaceShip::FPad* ASpaceShip::LandingPad() const
{
	if (bAutoLand || LandingSlotSec > 0.)
	{
		return &AutoLandPad;
	}
	const FPad* Best = nullptr;
	double BestSq = FMath::Square(PadReachCm);
	if (ReturnRoute && ReturnRoute->bActive && Pads.IsValidIndex(ReturnRoute->PadIndex))
	{
		const auto& Chosen = Pads[ReturnRoute->PadIndex];
		if (!Chosen.bTaken && FVector::DistSquared(Chosen.CentreCm, GetActorLocation())<BestSq && ReadPad(Chosen).Fits())
		{
			return &Chosen;
		}
	}
	for (const FPad& Pad : Pads)
	{
		const double FarSq = FVector::DistSquared(Pad.CentreCm, GetActorLocation());
		if (!Pad.bTaken && FarSq < BestSq && ReadPad(Pad).Fits())
		{
			Best = &Pad;
			BestSq = FarSq;
		}
	}
	return Best;
}

bool ASpaceShip::HoldsPad(const FVector& CentreCm) const
{
	return (bAutoLand || LandingSlotSec > 0.) && FVector::DistSquared(CentreCm, AutoLandPad.CentreCm) < 10000.;
}

const TCHAR* ASpaceShip::ApproachStage() const
{
	if (bLanded && NavigatorInTransit()) { return NavigatorStatus(); }
	if (bLanded && DepartureSec > 0.)
	{
		if (!IsEnginesOnline() || EngineSpoolProgress() < .995) { return TEXT("STARTING ENGINES"); }
		if (HasRampDoor() && !IsRampShut()) { return TEXT("SEALING RAMP"); }
		return TEXT("CLEAR TO LIFT");
	}
	if (!bAutoLand)
	{
		return bLanded ? TEXT("LANDED") : LandingSlotSec > 0. ? TEXT("CLEARED") : TEXT("MANUAL");
	}
	if (AutoRoute.Stage == spaceflight::landing::Phase::Align)
	{
		return HasMovingGear() && !IsGearDown() ? TEXT("WAITING FOR GEAR") : TEXT("ALIGN");
	}
	return AutoRoute.Stage == spaceflight::landing::Phase::Descend ? TEXT("FINAL DESCENT") : TEXT("APPROACH");
}

void ASpaceShip::ResetClearance()
{
	bAutoLand = bMfdLanding = bMfdJump = bMfdHail = false;
	LandingSlotSec = DepartureSec = 0.;
	AutoRoute = {};
}

void ASpaceShip::RequestLanding()
{
	if (!Pilot || !bPowerPlantOnline || bLanded || Jump != EJump::None)
	{
		Say(bLanded ? TEXT("ALREADY LANDED") : TEXT("HELM UNAVAILABLE"));
		return;
	}
	if (bAutoLand || LandingSlotSec > 0.)
	{
		// A second press explicitly delegates to the flight computer. This
		// takes the same guarded path as the pilot's L key on the next tick.
		bMfdLanding = true;
		return;
	}
	if (const FPad* Pad = LandingPad())
	{
		AutoLandPad = *Pad;
		LandingSlotSec = 90.;
		Say(TEXT("CLEARED   ") + Pad->Callsign().ToUpper());
	}
	else
	{
		Say(PadInReach() ? TEXT("NO FREE BERTH FOR THIS SHIP") : TEXT("NO PAD IN REACH"));
	}
}

void ASpaceShip::RequestDeparture()
{
	if (!Pilot || !bPowerPlantOnline)
	{
		return;
	}
	if (!bLanded)
	{
		if (LandingSlotSec > 0. || bAutoLand)
		{
			ResetClearance();
			Say(TEXT("BERTH RELEASED"));
		}
		return;
	}
	// A departure request prepares the ship. Only the pilot can lift it.
	if (NavigatorInTransit()) { return; }
	if (HasRampDoor() && !SetRamp(false))
	{
		Say(TEXT("RAMP OBSTRUCTED"));
		return;
	}
	if (bServiceOpen)
	{
		ToggleServiceHatch();
	}
	if (!bEnginesOnline)
	{
		SetEnginesOnline(true);
	}
	DepartureSec = 45.;
	Say(ApproachStage());
}

void ASpaceShip::TickClearance(FCommands& Commands, const double Dt)
{
	const bool bCanFly = Pilot && !bMapOpen && !bTacticalMap && bPowerPlantOnline && Jump == EJump::None;
	Commands.bAutoLand |= bMfdLanding && bCanFly;
	Commands.bJump |= bMfdJump && bCanFly;
	bMfdLanding = bMfdJump = false;
	DepartureSec = bLanded && Pilot ? FMath::Max(0., DepartureSec - Dt) : 0.;
	if (!bAutoLand && LandingSlotSec <= 0.)
	{
		return;
	}
	const bool bLeft = FVector::DistSquared(AutoLandPad.CentreCm, GetActorLocation()) > FMath::Square(PadReachCm * 1.125);
	if (bLeft || !Pilot || bCruise || Jump != EJump::None || AutoLandPad.bTaken)
	{
		if (AutoLandPad.bTaken && Pilot)
		{
			Say(TEXT("PAD OCCUPIED   APPROACH CANCELLED"));
		}
		ResetClearance();
		return;
	}
	if (!bAutoLand)
	{
		LandingSlotSec = bLanded ? 0. : FMath::Max(0., LandingSlotSec - Dt);
		if (!bLanded && LandingSlotSec <= 0.)
		{
			Say(TEXT("LANDING SLOT EXPIRED"));
		}
	}
}

bool ASpaceShip::TickAutoLand(const double Dt, FQuat& Attitude)
{
	const spaceflight::landing::Reading Read = ReadPad(AutoLandPad);
	const spaceflight::landing::Step Guide = spaceflight::landing::Guide(Dt, Read, AutoRoute);
	if (Guide.Obstructed || Guide.Touchdown)
	{
		if (Guide.Touchdown)
		{
			VelocityCm = FVector::ZeroVector;
			Say(TEXT("LANDED   ") + AutoLandPad.Callsign());
		}
		else
		{
			Say(TEXT("APPROACH BLOCKED   MANUAL CONTROL"));
		}
		ResetClearance();
		return false;
	}
	const FQuat PadOrientation = BerthFrame(AutoLandPad);
	const FQuat Goal = PadOrientation * FQuat(FVector::UpVector, Guide.YawRad);
	const double Gap = FMath::Max(.0001, Attitude.AngularDistance(Goal));
	const double Move = FMath::Min(1. - FMath::Exp(-1.7 * Dt), 1.45 * Dt / Gap);
	Attitude = FQuat::Slerp(Attitude, Goal, Move).GetNormalized();
	TurnRate = FVector::ZeroVector;
	const planet::Vec3d V = Guide.VelocityMps;
	VelocityCm = PadOrientation.RotateVector(FVector(V.x, V.y, V.z)) * 100.;
	ThrustNow = FMath::Lerp(ThrustNow, Guide.Load, 1. - FMath::Exp(-6. * Dt));
	return true;
}

bool ASpaceShip::ConsumePanelHail()
{
	const bool bRequested = bMfdHail;
	bMfdHail = false;
	return bRequested;
}

ASpaceRaider* ASpaceShip::RadioContact() const
{
	ASpaceRaider* Contact = RadioShip.Get();
	if (Contact && Contact->IsAlive() && !Contact->HasFled()
		&& FVector::DistSquared(GetActorLocation(), Contact->GetActorLocation()) < 9.e12)
	{
		return Contact;
	}
	return LockedRaider();
}

bool ASpaceShip::HasTransponderScan() const
{
	return ScannedShip.IsValid() && RadioContact() == ScannedShip.Get();
}

void ASpaceShip::SelectRadioContact()
{
	if (!Battle)
	{
		return;
	}
	// A radio contact is separate from the flight lock. Calling a friendly
	// courier must never redirect the pilot's combat or escort orders.
	TArray<ASpaceRaider*> Contacts = Battle->Craft();
	Contacts.RemoveAll([this](const ASpaceRaider* Other)
	{
		return !IsValid(Other) || !Other->IsAlive() || Other->HasFled()
			|| FVector::DistSquared(GetActorLocation(), Other->GetActorLocation()) >= 9.e12;
	});
	if (Contacts.IsEmpty())
	{
		RadioShip.Reset();
		Say(TEXT("NO CONTACTS IN RANGE"));
		return;
	}
	const int32 Current = Contacts.IndexOfByKey(RadioContact());
	RadioShip = Contacts[(Current + 1) % Contacts.Num()];
	Say(RadioShip->Title().ToUpper());
}

void ASpaceShip::ReadTransponder()
{
	if (ASpaceRaider* Contact = RadioContact())
	{
		ScannedShip = Contact;
		Say(FString::Printf(TEXT("%s   %s"), *Contact->Title().ToUpper(), Contact->FlightCue()));
	}
	else
	{
		Say(TEXT("SELECT A CONTACT"));
	}
}
