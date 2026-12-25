#include "SpaceWyvernHelm.h"
#include "SpaceWyvernSecond.h"
#include "SpaceWyvernTransferRig.h"
#include "SpaceCharacter.h"
#include "SpaceWyvernAttitude.h"
#include "SpaceWyvernGlass.h"

#include "SpaceShip.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PlanetActor.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceMechAudio.h"

namespace
{
	namespace HelmControls = wyvern::helm;

	FVector WyvernCm(const planet::Vec3d& P)
	{
		return {P.x, P.y, P.z};
	}

	planet::Vec3d PanelLocal(const FVector& P)
	{
		return {P.X, P.Y, P.Z};
	}

	void SetInstrumentPose(UStaticMeshComponent& Part, const FVector& Offset, const FQuat& Rotation)
	{
		if (!Offset.Equals(Part.GetRelativeLocation(), .001) ||
			!Rotation.Equals(Part.GetRelativeTransform().GetRotation(), 1.e-5))
		{
			Part.SetRelativeLocationAndRotation(Offset, Rotation);
		}
	}

	void TurnInstrument(UStaticMeshComponent& Part, const FVector& PivotCm, const FQuat& Rotation)
	{
		SetInstrumentPose(Part, PivotCm - Rotation.RotateVector(PivotCm), Rotation);
	}

	double TurnDial(const double Current, const double Goal, const double Seconds)
	{
		return Seconds <= 0. || FMath::Abs(Current-Goal) < .09 ? Goal
			: FMath::Lerp(Current, Goal, 1. - FMath::Exp(-20.*Seconds));
	}
}

bool ASpaceShip::HasWindowControls() const
{
	return WyvernGlass && WyvernGlass->HasFrame() && WyvernSwitches.Num()==HelmControls::Count;
}

void ASpaceShip::TickWyvernHelm(const double Dt)
{
	// Keep the rotation limits and lever travel from the generic station
	// solver, around the gimbal and slider actually fitted on this hull.
	const float Pull = static_cast<float>(WyvernTransfer ? WyvernTransfer->Inputs.Pitch.Position : -TurnRate.Y / 1.5);
	const float Lean = static_cast<float>(WyvernTransfer ? WyvernTransfer->Inputs.Bank.Position : (-TurnRate.X + .32*TurnRate.Z) / 1.5);
	const FVector Shaft = FSpaceShipErgonomicSolver::ComputeHotasStickTargetLocal(Pull, Lean).LocationCm
		- FSpaceShipErgonomicSolver::GetHotasStickPivotLocalCm();
	TurnInstrument(*WyvernStick, FVector(704., 34., 69.8),
		FQuat::FindBetweenNormals(FVector::UpVector, Shaft.GetSafeNormal()));
	const float Demand = static_cast<float>(bCruise ? Throttle : ThrustNow);
	const FVector Slide = FSpaceShipErgonomicSolver::ComputeHotasThrottleTargetLocal(Demand).LocationCm
		- FSpaceShipErgonomicSolver::ComputeHotasThrottleTargetLocal(.5f).LocationCm;
	SetInstrumentPose(*WyvernThrottle, Slide, FQuat::Identity);
	const bool bPower = IsPowerPlantOnline() && !IsWrecked();
	const bool bAugment = bPower && Flight.Boost > .025;
	if (WyvernBurnGate && WyvernHoldKey)
	{
		WyvernThumbPress.X = HelmControls::KeyPress(WyvernThumbPress.X,bAugment ? 1. : 0.,Dt);
		WyvernThumbPress.Y = HelmControls::KeyPress(WyvernThumbPress.Y,bPower && Flight.HoldMps > .0 ? 1. : 0.,Dt);
		SetInstrumentPose(*WyvernBurnGate, -FVector::UpVector * (HelmControls::Quadrant.StrokeCm*WyvernThumbPress.X), FQuat::Identity);
		SetInstrumentPose(*WyvernHoldKey, -FVector::UpVector * (HelmControls::Column.StrokeCm*WyvernThumbPress.Y), FQuat::Identity);
	}
	if (WyvernAttitude.IsValid() && Planet)
	{
		WyvernAttitude->Tick(*this,GetActorQuat().UnrotateVector(Planet->UpAt(GetActorLocation())),Dt);
	}
	else if (WyvernBank && Planet)
	{
		const FVector Vertical = GetActorQuat().UnrotateVector(Planet->UpAt(GetActorLocation()));
		// Hold the card through the singularity when pointing straight up.
		if (Vertical.Y*Vertical.Y + Vertical.Z*Vertical.Z > .004)
		{
			const double Angle = -FMath::Atan2(Vertical.Y, Vertical.Z);
			const double Step = FMath::Max(0., Dt*6.0);
			WyvernRollRad = Dt <= 0. ? Angle
				: FMath::UnwindRadians(WyvernRollRad+FMath::Clamp(FMath::UnwindRadians(Angle-WyvernRollRad), -Step, Step));
		}
		TurnInstrument(*WyvernBank, FVector(767.4, 0., 100.6), FQuat(FVector::ForwardVector, WyvernRollRad));
	}

	const double TargetSpeedDeg=wyvern::faceplate::Degrees(Flight.Governor);
	if (WyvernTransfer && WyvernTransfer->Governor.Advance(Dt,TargetSpeedDeg))
	{
		const double Before=LimitDialDeg;
		auto& Wheel=WyvernTransfer->Governor;
		LimitDialDeg=Wheel.CapDeg;
		// The notches are spaced like the ten marks on the face. A
		// rapid roll across several still emits at most one click/frame.
		if (WyvernTransfer->Turning.Cap.IsValid()
			&& FMath::RoundToInt((LimitDialDeg+120.)*.0375)!=FMath::RoundToInt((Before+120.)*.0375))
		{
			SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorLatch,
				WyvernTransfer->Turning.Cap->GetComponentLocation(),.094f,LimitDialDeg>Before ? 1.94f : 1.71f);
		}
		if (!Wheel.Active)
		{
			WyvernTransfer->Turning={};
			WyvernTransfer->Hands[0].ReturnS=wyvern::transfer::Stroke::Retract;
		}
	}
	else { LimitDialDeg=TurnDial(LimitDialDeg,TargetSpeedDeg,Dt); }
	const double Wanted=120.*(CabinLights-1);
	const double NextLight=WyvernTransfer ? CabinDialDeg+FMath::UnwindDegrees(Wanted-CabinDialDeg) : Wanted;
	CabinDialDeg = FMath::UnwindDegrees(TurnDial(CabinDialDeg, NextLight, Dt));
	using FilterMode = spaceflight::canopy::FilterMode;
	const FilterMode Shade = WyvernGlass ? WyvernGlass->Filter.Mode : FilterMode::Automatic;
	const bool bHeating = WyvernGlass && WyvernGlass->Pane.Heater;
	if (HasWindowControls())
	{
		FilterDialDeg = TouchedSwitch[0]==HelmControls::Tint && MfdPressSec[0]>0.
			? FMath::Lerp(FilterFromDeg, FilterToDeg, HelmControls::WindowStroke::Fraction(MfdPressSec[0]))
			: TurnDial(FilterDialDeg,WyvernGlass->Filter.DialDeg(),Dt);
		const double Roll = HelmControls::WindowStroke::WristRoll(MfdPressSec[0],FilterToDeg-FilterFromDeg);
		FilterWristDeg = FMath::FInterpConstantTo(FilterWristDeg,Roll,Dt,446.);
	}
	// A soft increase at the selected switch acknowledges the click
	// immediately. Keep the old status colour until the contact closes.
	int32 Pending=0;
	if (WyvernTransfer)
	{
		for (const auto& Hand : WyvernTransfer->Hands)
		{
			const int32 Key=Hand.Active.Key;
			if (!Hand.bApplied && Key>=0 && Key<HelmControls::Count) { Pending|=1<<Key; }
		}
	}
	const int32 Bits = (bPower ? 1 : 0) | (IsEnginesOnline() ? 2 : 0) | (bDecoupled ? 4 : 0)
		| (IsGearDown() ? 8 : 0) | (IsGearUp() ? 16 : 0) | (IsRampShut() ? 32 : 0)
		| (Flight.HoldMps > .0 ? 64 : 0) | (CabinLights << 7) | (bAugment ? 512 : 0)
		| (static_cast<int32>(Shade)<<10) | (bHeating ? 4096 : 0) | (Pending<<13);
	if (Bits != IndicatorMask)
	{
		for (int32 Lamp=0; Lamp<WyvernThumbLamps.Num(); ++Lamp)
		{
			if (UMaterialInstanceDynamic* Lens = WyvernThumbLamps[Lamp])
			{
				const bool bBoostKey = Lamp < 2;
				const bool bHeld = bBoostKey ? bAugment : Lamp < 4 && Flight.HoldMps > .0;
				const FLinearColor Colour = bBoostKey ? (wyvern2::Calm() ? wyvern2::WarmWhite : FLinearColor(1.f,.25f,.035f))
					: bHeld ? FLinearColor(.08f,1.f,.48f) : FLinearColor(.18f,.81f,.92f);
				Lens->SetVectorParameterValue(TEXT("EmissiveColor"),Colour);
				Lens->SetScalarParameterValue(TEXT("EmissiveStrength"),!bPower ? 0.f : bHeld ? 1750.f : 475.f);
			}
		}
	}
	for (int32 Key = 0; Key < WyvernSwitches.Num(); ++Key)
	{
		const int32 Slot = HelmControls::Display(Key);
		const USpaceDiegeticScreenComponent* Touchscreen = CockpitMfd(Slot);
		UStaticMeshComponent* Cap = WyvernSwitches[Key];
		if (IsValid(Cap) && IsValid(Touchscreen))
		{
			const FTransform& Panel = Touchscreen->GetRelativeTransform();
			const double Degrees = Key == HelmControls::Limit ? LimitDialDeg : Key == HelmControls::Cabin ? CabinDialDeg
				: Key == HelmControls::Tint ? FilterDialDeg : 0.;
			const double Press=TouchedSwitch[Slot]!=Key ? 0. : WyvernTransfer
				? wyvern::transfer::Stroke::DisplacementCm(Key,MfdPressSec[Slot])
				: HelmControls::PressCm(Key,MfdPressSec[Slot]);
			const FVector Centre = WyvernCm(HelmControls::SocketCm(Key)) - FVector::ForwardVector * Press;
			SetInstrumentPose(*Cap, Panel.TransformPosition(Centre), Panel.GetRotation()
				* FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Degrees)));
		}
		UMaterialInstanceDynamic* Lens = WyvernIndicators[Key];
		if (Bits != IndicatorMask && Lens)
		{
			const bool bLit = bPower && (Key != HelmControls::Start || IsEnginesOnline()) &&
				(Key != HelmControls::Assist || !bDecoupled) && (Key != HelmControls::Gear || !IsGearUp());
			const bool bCaution = (Key == HelmControls::Ramp && !IsRampShut()) || (Key == HelmControls::Gear && !IsGearDown())
				|| (Key == HelmControls::Tint && Shade==FilterMode::Shade) || (Key == HelmControls::Demist && bHeating);
			const bool bGreen = Key == HelmControls::Start || Key == HelmControls::Gear || Key == HelmControls::Ramp ||
				(Key == HelmControls::Limit && Flight.HoldMps > .0) || (Key == HelmControls::Tint && Shade==FilterMode::Clear);
			const bool bStandby = !bLit && Key == HelmControls::Start && !IsWrecked();
			const FLinearColor Colour = bStandby ? (wyvern2::Calm() ? FLinearColor(.80f,.72f,.58f) : FLinearColor(1.f,.25f,.03f))
				: !bLit ? FLinearColor(.046f, .058f, .067f) : bCaution ? FLinearColor(1.f, .21f, .02f)
				: Key == HelmControls::Cabin && CabinLights == 2 ? FLinearColor(.91f, .04f, .015f)
				: bGreen ? FLinearColor(.04f, 1.f, .49f) : FLinearColor(.13f, .66f, .92f);
			Lens->SetVectorParameterValue(TEXT("EmissiveColor"), Colour);
			const float Level=bStandby ? 2300.f : bLit ? 1710.f : 0.f;
			const bool bArmed=(Pending & (1<<Key))!=0;
			Lens->SetScalarParameterValue(TEXT("EmissiveStrength"),Level*(bArmed ? 1.85f : 1.f));
		}
	}
	IndicatorMask = Bits;
}

void ASpaceShip::PickWyvernSwitch(const FVector& Origin, const FVector& Ray, double NearestCm, const bool bClick)
{
	for (int32 Slot = 0; Slot < 2; ++Slot)
	{
		if (const USpaceDiegeticScreenComponent* Touchscreen = CockpitMfd(Slot); IsValid(Touchscreen) && Touchscreen->IsRegistered())
		{
			const FTransform& Panel = Touchscreen->GetComponentTransform();
			const int32 Hit = HelmControls::Pick(Slot, PanelLocal(Panel.InverseTransformPosition(Origin)),
				PanelLocal(Panel.InverseTransformVector(Ray)), NearestCm);
			if (WyvernSwitches.IsValidIndex(Hit) && IsValid(WyvernSwitches[Hit]))
			{
				FocusedSwitch = Hit;
			}
		}
	}
	if (bClick && FocusedSwitch != INDEX_NONE)
	{
		if (WyvernTransfer) { TapWyvernControl(FocusedSwitch); return; }
		const int32 Slot = HelmControls::Display(FocusedSwitch);
		if (HelmControls::WindowControl(FocusedSwitch))
		{
			// Buffer a second detent without snapping the extended hand
			// back to the grip between clicks. The opposite arm is free.
			if (TouchedSwitch[Slot]==FocusedSwitch && MfdPressSec[Slot]>0.) { WindowQueued[Slot]=true; }
			else { BeginWindowSwitch(FocusedSwitch,false); }
			return;
		}
		PendingSwitch = TouchedSwitch[Slot] = FocusedSwitch;
		MfdPressSec[Slot] = .31;
		SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ElevatorLatch,
			WyvernSwitches[FocusedSwitch]->GetComponentLocation(), .22f, HelmControls::Rotary(FocusedSwitch) ? 1.18f : 1.48f);
	}
}

double ASpaceShip::FocusedCockpitPress() const
{
	if (!WyvernFaceplate || !WyvernTransfer) { return IsTouchingMfd() ? 1. : -1.; }
	if (FocusedSwitch==INDEX_NONE)
	{
		const auto* Screen=CockpitMfd(FocusedMfdSlot);
		return IsValid(Screen) ? Screen->FocusedMfdContact() : -1.;
	}
	const int32 Slot=HelmControls::Display(FocusedSwitch);
	if (TouchedSwitch[Slot]!=FocusedSwitch) { return -1.; }
	const auto& Wheel=WyvernTransfer->Governor;
	if (FocusedSwitch==HelmControls::Limit && Wheel.Active)
	{
		return FMath::Clamp(Wheel.Age/wyvern::faceplate::Wheel::ReachS,0.,1.);
	}
	if (MfdPressSec[Slot]<=0.) { return -1.; }
	const bool bWindow=HelmControls::WindowControl(FocusedSwitch);
	const double Duration=bWindow ? HelmControls::WindowStroke::Duration(FocusedSwitch) : wyvern::transfer::Stroke::Duration;
	const double Contact=bWindow ? HelmControls::WindowStroke::Close(FocusedSwitch) : wyvern::transfer::Stroke::Contact;
	return FMath::Clamp((Duration-MfdPressSec[Slot])/Contact,0.,1.);
}

FString ASpaceShip::CockpitSwitchAction() const
{
	switch (FocusedSwitch)
	{
	case HelmControls::Start: return !IsPowerPlantOnline() || !IsEnginesOnline() ? TEXT("RESTART POWER AND ENGINES") : TEXT("CHECK ENGINES");
	case HelmControls::Limit:
		return FString::Printf(TEXT("%s   WHEEL   LIMIT %.0f%%"), Flight.HoldMps > .0 ? TEXT("RELEASE SPEED") : TEXT("HOLD SPEED"),
			100.*Flight.Governor);
	case HelmControls::Assist: return bDecoupled ? TEXT("ENABLE FLIGHT ASSIST") : TEXT("DISABLE FLIGHT ASSIST");
	case HelmControls::Gear: return GearWant < .5 ? TEXT("LOWER GEAR") : TEXT("RAISE GEAR");
	case HelmControls::Cabin: return CabinLights == 0 ? TEXT("CABIN LIGHTS ON") : CabinLights == 1 ? TEXT("RED CABIN LIGHTS") : TEXT("CABIN LIGHTS OFF");
	case HelmControls::Ramp:
		return NavigatorInTransit() ? TEXT("CHECK RAMP HOLD") : RampWant < .5 ? TEXT("OPEN RAMP") : TEXT("CLOSE RAMP");
	case HelmControls::Tint:
		if (!WyvernGlass) { return {}; }
		return WyvernGlass->Filter.Mode==spaceflight::canopy::FilterMode::Automatic ? TEXT("SHADE WINDSCREEN") :
			WyvernGlass->Filter.Mode==spaceflight::canopy::FilterMode::Shade ? TEXT("CLEAR WINDSCREEN") : TEXT("AUTOMATIC SUN FILTER");
	case HelmControls::Demist:
		return !IsPowerPlantOnline() ? TEXT("DEMIST REQUIRES POWER") :
			WyvernGlass && WyvernGlass->Pane.Heater ? TEXT("TURN OFF DEMIST") : TEXT("HEAT WINDSCREEN");
	default: return {};
	}
}

void ASpaceShip::ConsumeWyvernSwitch(FCommands& Commands)
{
	const int32 Key = PendingSwitch;
	PendingSwitch = INDEX_NONE;
	if (!Pilot || !HasMovingControls() || Commands.bLeave || IsWrecked())
	{
		return;
	}
	// Send a single pulse to the same control paths as keys and MFDs.
	switch (Key)
	{
	case HelmControls::Start:
		if (IsEnginesOnline() && IsPowerPlantOnline())
		{
			Say(TEXT("POWER AND ENGINES ONLINE"));
		}
		Commands.bRestartPower = true;
		break;
	case HelmControls::Limit:  Commands.bToggleHold = true; break;
	case HelmControls::Assist: Commands.bDecouple = true; break;
	case HelmControls::Gear:   Commands.bGear = true; break;
	case HelmControls::Cabin:
		SetLightChannel(ELightChannel::Cabin, (CabinLights + 1) % 3);
		Say(CabinLights == 0 ? TEXT("CABIN LIGHTS OFF") : CabinLights == 1 ? TEXT("CABIN LIGHTS ON") : TEXT("RED CABIN LIGHTS"));
		break;
	case HelmControls::Ramp:   Commands.bRamp = true; break;
	default: break;
	}
}

double ASpaceShip::WindowTouchSeconds(bool bHeater) const
{
	const int32 Slot = bHeater ? 1 : 0;
	const int32 Key = TouchedSwitch[Slot];
	return HelmControls::WindowControl(Key) && MfdPressSec[Slot] > 0.
		? HelmControls::WindowStroke::Duration(Key) - MfdPressSec[Slot] : -1.;
}

void ASpaceShip::BeginWindowSwitch(int32 Key,bool bHeld)
{
	if (!HasWindowControls()) { return; }
	const int32 Slot = HelmControls::Display(Key);
	WindowQueued[Slot] = false;
	TouchedSwitch[Slot] = Key;
	MfdPressSec[Slot] = HelmControls::WindowStroke::Duration(Key) - (bHeld ? .094 : 0.);
	if (Key == HelmControls::Tint)
	{
		auto Next = WyvernGlass->Filter;
		Next.Advance();
		FilterFromDeg = FilterDialDeg;
		FilterToDeg = Next.DialDeg();
	}
}

void ASpaceShip::MoveScreenTouch(int32 Slot,double Before,double Remaining)
{
	if (!HasMovingControls() || !HelmControls::TouchStroke::Closes(Before,Remaining)) { return; }
	const bool bCooling = CoolingTouchSlot==Slot;
	if (bCooling)
	{
		CoolingTouchSlot=INDEX_NONE;
		if (WyvernTransfer)
		{
			const auto Packet=WyvernTransfer->Cooling;
			WyvernTransfer->Cooling={};
			if (!Packet.Operator.IsValid() || Packet.Operator.Get()!=Pilot.Get() || !Packet.Panel.IsValid()
				|| Packet.Panel.Get()!=CockpitMfd(Slot) || !Packet.Panel->IsRegistered()) { return; }
		}
	}
	USpaceDiegeticScreenComponent* Screen = CockpitMfd(Slot);
	if (!IsValid(Pilot) || Gunner || !IsValid(Screen) || !Screen->IsPowered() || !IsPowerPlantOnline() ||
		IsWrecked() || IsSeatTransitioning() || Jump!=EJump::None) { return; }
	const FVector2D UV = MfdPressUV[Slot];
	if (bCooling)
	{
		// Never let a deferred touch select a different action if the
		// display was repaged, lost power or went offline during reach.
		if (!IsEnginesOnline() || Screen->GetActiveMfdPage()!=ESpaceMfdPage::Heat) { return; }
		const bool bTarget = Screen->Buttons().ContainsByPredicate([&UV](const FSpaceScreenButton& Button)
		{
			return Button.bEnabled && Button.Id==TEXT("mfd_heat_rapid") && Button.RectUV.IsInside(UV);
		});
		if (!bTarget || !Screen->ClickAtUV(UV)) { return; }
	}
	Screen->ShowMfdContact(UV);
	SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorLatch,
		Screen->GetComponentLocation(),bCooling ? .14f : .095f,bCooling && Induction.Rapid ? 1.76f : 1.47f);
}

void ASpaceShip::MoveWindowSwitch(int32 Slot,double Before,double Remaining)
{
	const int32 Key = TouchedSwitch[Slot];
	if (!HelmControls::WindowControl(Key) || !HasWindowControls() || !IsValid(Pilot) ||
		!IsValid(CockpitMfd(Slot)) || !IsValid(WyvernSwitches[Key]) ||
		Gunner || IsWrecked() || IsSeatTransitioning()) { return; }
	if (HelmControls::WindowStroke::Closes(Key,Before,Remaining))
	{
		const bool bDial = Key == HelmControls::Tint;
		SpaceMechAudio::PlayOneShot(GetWorld(), ESpaceMechSound::ElevatorLatch,
			WyvernSwitches[Key]->GetComponentLocation(), bDial ? .21f : .18f, bDial ? 1.19f : 1.51f);
		if (bDial)
		{
			WyvernGlass->Filter.Advance();
			Say(!IsPowerPlantOnline() ? TEXT("FILTER SET   WAITING FOR POWER") :
				WyvernGlass->Filter.Mode==spaceflight::canopy::FilterMode::Automatic ? TEXT("WINDSCREEN   AUTO") :
				WyvernGlass->Filter.Mode==spaceflight::canopy::FilterMode::Shade ? TEXT("WINDSCREEN   SHADED") : TEXT("WINDSCREEN   CLEAR"));
		}
		else
		{
			auto& Pane = WyvernGlass->Pane;
			Pane.SetHeater(!Pane.Heater,IsPowerPlantOnline());
			RefreshCockpitMfdTelemetry();
			Say(!IsPowerPlantOnline() ? TEXT("DEMIST REQUIRES POWER") :
				Pane.Heater ? TEXT("DEMIST ON   HEATING") : TEXT("DEMIST OFF   COOLING"));
		}
	}
	if (Remaining<=0. && WindowQueued[Slot]) { BeginWindowSwitch(Key,true); }
}

FVector ASpaceShip::ThumbKeyCentreCm(const bool bRightHand) const
{
	const UStaticMeshComponent* Plunger = bRightHand ? WyvernHoldKey.Get() : WyvernBurnGate.Get();
	if (!Plunger) { return FVector::ZeroVector; }
	const FVector Surface = WyvernCm(HelmControls::Grip(bRightHand).KeyCm);
	return ToShipM(Plunger->GetComponentTransform().TransformPosition(Surface))*100.;
}

void ASpaceShip::MatchWyvernHands(FSpaceShipErgonomicPoseTarget& Pose) const
{
	// The animation layer solves for wrist bones. Offset by palm thickness
	// and the length from the wrist to the knuckles on each actual grip.
	Pose.bPalmFrames = true;
	Pose.LeftThumbPress = static_cast<float>(WyvernThumbPress.X);
	Pose.RightThumbPress = static_cast<float>(WyvernThumbPress.Y);
	const bool bShaped = WyvernThumbPress.X >= 0.;
	for (int32 Slot = 0; Slot < 2; ++Slot)
	{
		const bool bRightHand = Slot == 1;
		FSpaceErgonomicEffectorTarget& Hand = bRightHand ? Pose.RightHandTarget : Pose.LeftHandTarget;
		const FTransform& Grip = (bRightHand ? WyvernStick : WyvernThrottle)->GetComponentTransform();
		const auto& Fit = HelmControls::Grip(bRightHand);
		const FVector RestCm = bShaped ? WyvernCm(Fit.WristCm) : bRightHand ? FVector(695.6, 37.8, 84.9) : FVector(700.3, -34., 87.3);
		const FVector Forward = bShaped ? WyvernCm(Fit.Along) : bRightHand ? FVector(1., -.145, .026) : FVector(1., .03, -.19);
		const FVector Across = bShaped ? WyvernCm(Fit.Across) : bRightHand ? FVector(-.152, 0., -.988) : FVector::RightVector;
		const FQuat RestRot = Grip.GetRotation() * FRotationMatrix::MakeFromXY(Forward, Across).ToQuat();
		Hand.LocationCm = Grip.TransformPosition(RestCm);
		Hand.Rotation = RestRot.Rotator();

		const double Reach = bRightHand ? Pose.RightMfdReachAlpha : Pose.LeftMfdReachAlpha;
		const USpaceDiegeticScreenComponent* Touchscreen = CockpitMfd(Slot);
		if (Reach <= .0 || !IsValid(Touchscreen))
		{
			continue;
		}
		const FVector2D UV = MfdPressUV[Slot];
		const FVector2D Size = Touchscreen->PhysicalSizeCm();
		const int32 Key = TouchedSwitch[Slot];
		const double Depth=WyvernTransfer ? wyvern::transfer::Stroke::DisplacementCm(Key,MfdPressSec[Slot])
			: HelmControls::PressCm(Key,MfdPressSec[Slot]);
		FVector TouchCm = Key == INDEX_NONE
			? FVector(0., (.5 - UV.X)*Size.X, (.5 - UV.Y)*Size.Y)
			: WyvernCm(HelmControls::ContactCm(Key)) - FVector::ForwardVector*Depth;
		const bool bTurning = Key==HelmControls::Tint;
		const auto* Wheel=Key==HelmControls::Limit && WyvernTransfer ? &WyvernTransfer->Governor : nullptr;
		if (Wheel && Wheel->PadCm>0.)
		{
			const FQuat Dial(FVector::ForwardVector,FMath::DegreesToRadians(LimitDialDeg));
			TouchCm+=Dial.RotateVector(FVector::UpVector*Wheel->PadCm);
		}
		if (bTurning)
		{
			// Follow the raised index on the rotating cap, including while
			// the hand lifts away. The wrist turns about the fingertip.
			const FQuat Dial(FVector::ForwardVector, FMath::DegreesToRadians(FilterDialDeg));
			TouchCm += Dial.RotateVector(FVector::UpVector*.78);
		}
		const FTransform& Panel = Touchscreen->GetComponentTransform();
		const FVector Touch = Panel.TransformPosition(TouchCm);
		const FVector Shoulder = FromShipM(FVector(6.68, bRightHand ? .19 : -.19, 1.09));
		const FVector Point = ((Touch-Shoulder).GetSafeNormal()*.54-Panel.GetRotation().GetForwardVector()*.46).GetSafeNormal();
		FQuat PointRot = FRotationMatrix::MakeFromXZ(Point, GetActorUpVector()).ToQuat();
		if (bTurning)
		{
			PointRot = PointRot*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(FilterWristDeg));
		}
		if (Wheel && Wheel->TwistDeg!=0.)
		{
			PointRot=PointRot*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Wheel->TwistDeg));
		}
		const FVector Wrist = Touch - PointRot.RotateVector(WyvernCm(HelmControls::ContactFromWristCm(bRightHand)));
		const FVector Arc = GetActorUpVector()*5.2 + GetActorRightVector()*(bRightHand ? 1.4 : -1.4);
		const auto Stroke=wyvern::transfer::Panel(bRightHand,Reach);
		const double Alpha=WyvernTransfer ? Stroke.Wrist : Reach;
		Hand.LocationCm = FMath::Lerp(Hand.LocationCm, Wrist, Alpha) + Arc*(4.*Alpha*(1.-Alpha));
		if (WyvernTransfer) { Hand.LocationCm+=Grip.TransformVectorNoScale(WyvernCm(Stroke.ClearanceCm)); }
		Hand.Rotation = FQuat::Slerp(RestRot, PointRot, Alpha).Rotator();
	}
}

