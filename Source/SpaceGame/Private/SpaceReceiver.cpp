#include "SpaceReceiver.h"

#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceCourierRack.h"
#include "SpaceGameMode.h"
#include "SpaceProps.h"
#include "SpaceShip.h"
#include "SpaceWyvernCabin.h"
#include "PlanetActor.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "SpaceOptions.h"

namespace
{
	bool AnimateReceiver()
	{
		static const bool Enabled = !FParse::Param(FCommandLine::Get(),TEXT("LegacyReceiver"));
		return Enabled;
	}

	SpaceReceiverMotion::FArm ScannerArm(const USkeletalMeshComponent& Mesh, bool Right, const FVector& Eye,
		const FVector& Front, const FVector& Side, const FVector& Up)
	{
		const FVector Shoulder = Mesh.GetSocketLocation(Right ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		const FVector Elbow = Mesh.GetSocketLocation(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
		const FVector Wrist = Mesh.GetSocketLocation(Right ? TEXT("hand_r") : TEXT("hand_l"));
		const FVector Knuckle = Mesh.GetSocketLocation(Right ? TEXT("middle_01_r") : TEXT("middle_01_l"));
		const double Reach = FVector::Distance(Shoulder,Elbow) + FVector::Distance(Elbow,Wrist);
		const FVector Offset = Shoulder-Eye;
		if (!(Reach > 40. && Reach < 76. && Offset.SizeSquared() < 72.*72.))
		{
			// A missing or freshly bound rig has no prior pose yet.
			return {-13.,Right ? 14. : -14.,-25.,55.2,1.};
		}
		return {Offset.Dot(Front),Offset.Dot(Side),Offset.Dot(Up),Reach,
			FMath::Clamp(FVector::Distance(Wrist,Knuckle)/8.604,.88,1.13)};
	}
}

FSpaceReceiver::FTarget FSpaceReceiver::Read(const ASpaceCharacter& Walker, const APlanetActor& Planet,
	const SpaceSurvey::FBook& Book, int32 Day)
{
	using namespace SpaceSurvey;
	FTarget Pick;
	const FVector From = Walker.InteractionHeadCm();
	const FVector Along = Walker.InteractionAim().GetSafeNormal();
	const ASpaceShip* Ship = Walker.ShipOf();
	const FCollisionQueryParams Query(TEXT("HandScanner"),false,&Walker);
	FHitResult Hit;
	const bool bBlocked = Walker.GetWorld()->LineTraceSingleByChannel(Hit,From,From+100.*MaxTerrainRangeM*Along,
		ECC_Visibility,Query);
	const AActor* Surface = bBlocked ? Hit.GetActor() : nullptr;
	const double Distance = bBlocked ? Hit.Distance * .01 : MaxTerrainRangeM;
	Pick.DistanceM = Distance;
	Pick.At = Hit.ImpactPoint;
	if (const auto* Crate = Cast<ASpaceCrate>(Surface))
	{
		Pick.Kind = EKind::Crate;
		Pick.Id = Crate->GetUniqueID()+1u;
		Pick.Title = Crate->IsPortableKit() ? TEXT("SERVICE KIT") : TEXT("CARGO CASE");
		Pick.Top = TEXT("25 KG");
		Pick.Bottom = Crate->IsPortableKit() ? TEXT("CABIN RACK") : TEXT("LOOSE FREIGHT");
		Pick.Detail = TEXT("HAND CARRY");
		Pick.Hint = TEXT("STOW AND LIFT WITH F");
		return Pick;
	}

	// The cabin's working faces are lighter than the hull mesh and use
	// precise ship-local selection. A nearer wall or person still occludes.
	const bool bOwnHull = IsValid(Ship) && Surface && (Surface == Ship || Surface->IsOwnedBy(Ship));
	if (IsValid(Ship) && (!bBlocked || bOwnHull || Distance > 2.65))
	{
		const auto* Cabin = Ship->CabinEquipment();
		const auto Rack = Cabin ? Cabin->PortableKit() : nullptr;
		if (Rack && Rack->Aimed(Walker))
		{
			Pick.Kind = EKind::Rack;
			Pick.Id = 301;
			Pick.Title = TEXT("SERVICE RACK");
			Pick.Top = Rack->Load() ? TEXT("KIT   25 KG") : TEXT("EMPTY");
			Pick.Bottom = FString::Printf(TEXT("%d HOLD CASES"),Cabin->CasesLoaded());
			Pick.Detail = FString::Printf(TEXT("FREIGHT    %.0f KG"),Cabin->FreightKg());
			Pick.Hint = Rack->Load() ? TEXT("F TO TAKE THE KIT") : TEXT("BRING THE ORANGE KIT");
			return Pick;
		}
		FSpaceFault Fault;
		bool bAtHatch = false;
		const bool bWork = Ship->WorkInReach(From,Along,Fault,&bAtHatch);
		if (bAtHatch || bWork)
		{
			Pick.Kind = EKind::Panel;
			Pick.Id = 500 + (Fault.bConduit ? 1000 : 0) + Fault.Index;
			Pick.Title = bAtHatch ? TEXT("M7   SERVICE") : TEXT("ENGINEERING");
			Pick.Top = bWork ? Fault.Name.ToUpper() : TEXT("INSPECTION COVER");
			Pick.Bottom = bWork ? FString::Printf(TEXT("CONDITION    %.0f%%"),100.*Fault.Health) :
				FString::Printf(TEXT("OPEN    %.0f%%"),100.*Ship->ServiceHatchState());
			Pick.Detail = bWork ? (Fault.bConduit ? TEXT("CONDUIT") : TEXT("COMPONENT")) : TEXT("PORT SIDE");
			Pick.Hint = !bWork ? TEXT("CHECK THE COVER") : Fault.Health < .99f ? TEXT("SERVICE RECOMMENDED") : TEXT("READY");
			return Pick;
		}
		if (bOwnHull)
		{
			Pick.Kind = EKind::Ship;
			Pick.Id = Ship->GetUniqueID()+1u;
			Pick.Title = Ship->Class().Name.ToUpper();
			Pick.Top = FString::Printf(TEXT("HULL    %.0f%%"),Ship->HullLevel()*100.);
			Pick.Bottom = FString::Printf(TEXT("FUEL    %.0f%%"),Ship->JumpFuel()*100.);
			Pick.Detail = Cabin ? FString::Printf(TEXT("%d CASES    %.0f KG"),Cabin->CasesLoaded(),Cabin->FreightKg()) :
				Ship->Class().Maker.ToUpper();
			const int32 Faults = Ship->Machinery().Faults().Num();
			Pick.Hint = Faults ? FString::Printf(TEXT("SERVICE LOG    %d OPEN"),Faults) : TEXT("NO OPEN FAULTS");
			return Pick;
		}
	}
	// Physics trails a quadtree handoff and the coarse tiles have no
	// collider at all. On a miss, hit only visible terrain along the
	// original ray. Never read through another object or an occupied ship.
	const bool bOutside = !Walker.IsAboard();
	int32 DrawLevel = INDEX_NONE;
	const bool bDrawn = !bBlocked && bOutside &&
		Planet.TraceDrawnGround(From, From + 100.*MaxTerrainRangeM*Along, Pick.At, DrawLevel);
	if ((Surface == &Planet || bDrawn) && bOutside)
	{
		if (bDrawn) { Pick.DistanceM = FVector::Distance(From,Pick.At) * .01; }
		// Sampling the same patch as movement and scatter keeps local
		// weather, slope and temperature in phase with what the player sees.
		const auto& Model = Planet.Terrain();
		const auto Position = Planet.ToPlanetM(Pick.At);
		const auto Direction = planet::normalized(Position);
		const double Level = Model.heightAt(Direction);
		const auto Climate = Model.climateAt(Direction,Level);
		const auto Weather = Planet.WeatherAt(Pick.At);
		auto& Sample = Pick.Reading;
		Sample.Biome = Planet.GetActiveBiomeIdAtWorldPos(Pick.At);
		Sample.Seed = Model.params().seed;
		Sample.PositionM = FVector(Direction.x,Direction.y,Direction.z)*(Model.radiusM()+Level);
		Sample.Day = Day;
		Sample.ElevationM = Level;
		Sample.TemperatureC = Climate.temperatureC;
		Sample.Slope = Model.slopeDegAt(Direction);
		Sample.WindMps = planet::length(Weather.windMps);
		if (Sample.Valid())
		{
			Pick.Kind = EKind::Ground;
			Pick.Id = HashCombineFast(Sample.Seed,GetTypeHash(Sample.Biome)) | 1u;
			Pick.Title = Sample.Habitat();
			Pick.Top = FString::Printf(TEXT("%+.0f M    %+.0f C"),Level,Sample.TemperatureC);
			Pick.Bottom = FString::Printf(TEXT("%.0f DEG    %.1f M/S"),Sample.Slope,Sample.WindMps);
			Pick.Detail = Sample.Region() + TEXT("    ") + Sample.Coordinates();
			const SpaceSurvey::FEntry* Record = Book.Find(Sample);
			if (Record && !Record->Second)
			{
				const double Gap = FVector::Dist(Record->First.PositionM,Sample.PositionM);
				Pick.Hint = Gap >= TransectM ? TEXT("READY FOR SAMPLE B") :
					FString::Printf(TEXT("MOVE %.0f M FROM FIRST"),FMath::CeilToDouble(TransectM-Gap));
			}
			else { Pick.Hint = Record ? TEXT("TRANSECT COMPLETE") : TEXT("NEW HABITAT"); }
			return Pick;
		}
	}
	Pick.Title = Surface ? TEXT("NO DATA") : TEXT("SEEKING");
	Pick.Top = TEXT("AIM AT GROUND");
	Pick.Bottom = TEXT("CARGO OR HULL");
	Pick.Detail = TEXT("RANGE    18 M");
	Pick.Hint = TEXT("HOLD PRIMARY TO READ");
	return Pick;
}

bool FSpaceReceiver::Scan(const ASpaceCharacter& Walker, const APlanetActor& Planet, SpaceSurvey::FBook& Book,
	int32 Day, double Dt, bool bPressed)
{
	Notice = FMath::Max(0.,Notice-Dt);
	Query -= Dt;
	if (Leaf != INDEX_NONE || Raise < .95) { Lock = {}; return false; }
	// Increase sight sampling while the trigger is held. Measure the
	// cumulative displacement since acquisition, not just frame deltas.
	if (Query <= 0. || bPressed != bButton || (bPressed && Lock.Fill() + Dt/SpaceSurvey::DwellSec >= 1. && !Lock.bLatched))
	{
		Query = bPressed ? .042 : .095;
		Target = Read(Walker,Planet,Book,Day);
		Navigation.Reset();
		Needle = FVector2D::ZeroVector;
		if (Book.Lead() && Book.Lead()->Seed == Planet.Terrain().params().seed && !Walker.IsAboard())
		{
			const auto& Goal = Book.Lead().GetValue();
			const auto& P = Goal.PositionM;
			const FVector Offset = (Planet.FromPlanetM({P.X, P.Y, P.Z}) - Walker.GetActorLocation()) * .01;
			const FVector Up = Walker.GetActorUpVector();
			const FVector Forward = FVector::VectorPlaneProject(Walker.InteractionAim(),Up).GetSafeNormal();
			const FVector Right = Up.Cross(Forward);
			Needle = FVector2D(Offset.Dot(Right),-Offset.Dot(Forward)).GetSafeNormal();
			const double Metres = Offset.Size();
			const FString Range = Metres >= 1000. ? FString::Printf(TEXT("%.2f KM"),.001*Metres) :
				FString::Printf(TEXT("%.0f M"), Metres);
			Navigation = Range + TEXT("    ") + Goal.Habitat();
		}
	}
	const double DriftM = Target.Kind == EKind::Ground ? FVector::Dist(Anchor,Target.At)*.01 : 0.;
	const bool bComplete = Lock.Advance(Dt,bPressed,Target.Id,DriftM,.43+.016*Target.DistanceM);
	if (Lock.Seconds <= 0.) { Anchor = Target.At; }
	if (!bComplete) { return false; }
	const int32 Value = Target.Kind == EKind::Ground ? Book.Add(Target.Reading) : 0;
	if (!Book.Lead()) { Navigation.Reset(); Needle = FVector2D::ZeroVector; }
	Message = Value > 0 ? FString::Printf(TEXT("RECORDED    +%d CR DUE"),Value) : Target.Hint;
	Notice = 2.3;
	Refresh = 0.;
	return true;
}

bool ASpaceCharacter::IsSurveying() const
{
	return Receiver && Receiver->bOpen;
}

int32 ASpaceCharacter::SurveyCount() const
{
	const ASpaceGameMode* Realm = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Realm ? Realm->Surveys().Count() : 0;
}

double ASpaceCharacter::SurveyProgress() const
{
	return IsSurveying() ? Receiver->Lock.Fill() : 0.;
}

FString ASpaceCharacter::ScannerStatus() const
{
	if (!IsSurveying()) { return {}; }
	if (Receiver->Leaf >= 0) { return TEXT("Field notes"); }
	if (Receiver->Notice > 0.) { return Receiver->Message; }
	if (Receiver->Lock.bMoved) { return TEXT("Keep the spot steady"); }
	return Receiver->Target.Title;
}

void ASpaceCharacter::StowReceiver()
{
	if (!Receiver) { return; }
	Receiver->bOpen = false;
	Receiver->Lock = {};
	Receiver->Lift = {};
	Receiver->Raise = 0.;
	Receiver->Notice = 0.;
	if (Scanner) { Scanner->SetVisibility(false,true); }
}

void ASpaceCharacter::TickReceiver(FCommands& Input, float Dt)
{
	if (!Receiver && !Input.bToggleReceiver) { return; }
	ASpaceGameMode* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const bool bCanHold = Realm && Planet && CanHoldDrink() && !bPlayerSmartClaimActive && !Courier
		&& OrderStart < 0. && !Input.bUse && !Input.bJump && !Input.bToggleDrink
		&& !Input.bToggleCover && Input.Select < 0 && !ASpaceGameMode::IsMenuOpen(this);
	const bool bWasOpen = IsSurveying();
	const bool bPrimary = Input.bFire;
	const bool bAnimate = AnimateReceiver();
	if (bWasOpen && (!bCanHold || Input.bToggleReceiver || Realm->Pack().Count(TEXT("scanner")) < 1))
	{
		if (bAnimate && bCanHold && Input.bToggleReceiver && Realm->Pack().Count(TEXT("scanner")) > 0)
		{
			// Release gameplay immediately. Only a deliberate toggle carries
			// the prop back to the waist. Other actions can pre-empt the hands.
			Receiver->bOpen = false;
			Receiver->Lock = {};
			Receiver->Notice = 0.;
		}
		else { StowReceiver(); }
	}
	else if (bCanHold && Input.bToggleReceiver && !bWasOpen)
	{
		if (Realm->Pack().Count(TEXT("scanner")) < 1)
		{
			Realm->Announce(TEXT("You need a hand scanner in your pack."));
			return;
		}
		if (!Receiver) { Receiver = MakeShared<FSpaceReceiver>(); }
		if (!MountReceiver()) { Realm->Announce(TEXT("Scanner display unavailable")); return; }
		StowDrink();
		Hold(ESpaceItem::Hands);
		FinishPendingWeaponSwapImmediately();
		const auto Lift = Receiver->Lift;
		const double Time = Receiver->Time;
		const double Page = Receiver->Reading;
		const double Push = Receiver->Moment;
		*Receiver = {};
		if (Lift.Active())
		{
			Receiver->Lift = Lift;
			Receiver->Time = Time;
			Receiver->Reading = Page;
			Receiver->Moment = Push;
		}
		Receiver->bOpen = true;
		Receiver->bWaitForRelease = bPrimary;
	}
	if (!Receiver) { return; }
	FSpaceReceiver& Device = *Receiver;
	if (!Device.bOpen && Device.Lift.Active() && (!bCanHold || Input.bMelee || Input.bAim || Input.bRun ||
		(bPrimary && !bWasOpen && !Device.bButton)))
	{
		StowReceiver();
	}
	if (bWasOpen || Device.bOpen || Device.bButton)
	{
		Input.bFire = Input.bMelee = Input.bAim = false;
	}
	if (!bPrimary) { Device.bWaitForRelease = false; }
	const bool bTurn = Device.bOpen && Input.bReload;
	if (Device.bOpen)
	{
		Input.bRun = false;
		const auto& Entries = Realm->Surveys().Entries();
		if (Input.bReload)
		{
			Device.Leaf = Device.Leaf < Entries.Num() ? Device.Leaf + 1 : INDEX_NONE;
			Device.Refresh = Device.Notice = 0.;
			Device.Lock = {};
			Device.bWaitForRelease = bPrimary;
		}
		Input.bReload = false;
		if (Device.Leaf != INDEX_NONE && bPrimary)
		{
			Device.Leaf = INDEX_NONE;
			Device.Refresh = 0.;
			Device.bWaitForRelease = true;
		}
		Device.Reading = FMath::FInterpTo(Device.Reading,Device.Leaf >= 0 ? 1. : 0., Dt, 10.);
		Device.Moment = FMath::FInterpTo(Device.Moment, bPrimary ? 1. : 0., Dt, 21.);
		Device.Time += Dt;
		if (!bAnimate) { Device.Raise = FMath::SmoothStep(0.,SpaceSurvey::RaiseSec,Device.Time); }
		Device.Scan(*this,*Planet,Realm->Surveys(),Realm->Books().Day(),Dt,bPrimary && !Device.bWaitForRelease);
		Device.Refresh -= Dt;
		if (Device.Refresh <= 0.)
		{
			Device.Refresh = Device.Leaf == INDEX_NONE ? 1./14. : .5;
			const float Light = bAboard || !Realm->StationUpAt(GetActorLocation()).IsZero() ? 1800.f : 6800.f;
			if (Device.Nits != Light)
			{
				ScannerDisplay->SetScalarParameterValue(TEXT("Brightness"), Light);
				Device.Nits = Light;
			}
			Device.Draw(GetWorld(),ScannerPage,Realm->Surveys());
		}
	}
	if (bAnimate && (Device.bOpen || Device.Lift.Active()))
	{
		if (!Device.bOpen) { Device.Time += Dt; }
		Device.Lift.Step(Dt, Device.bOpen, bPrimary && !Device.bWaitForRelease, bTurn, PitchRad);
		Device.Raise = Device.Lift.Raise();
		if (!Device.Lift.Active() && Scanner) { Scanner->SetVisibility(false,true); }
	}
	Device.bButton = bPrimary && (Device.bOpen || bWasOpen || Device.bButton);
}

void ASpaceCharacter::UpdateReceiverPose(FSpaceNpcAnimBridgeState& State) const
{
	State.ScannerGrip = State.ScannerPress = State.ScannerDial = 0.f;
	State.bOperateScanner = false;
	if (!Receiver || (!Receiver->bOpen && !Receiver->Lift.Active()) || !Scanner || !GetMesh()) { return; }
	const auto& Meter = *Receiver;
	// Work in the local frame of the visitor. Roll on the ship and the
	// planet's normal both move the body and the reader as one assembly.
	const FVector Up = GetActorUpVector();
	const FVector Gaze = LookDirection().GetSafeNormal();
	const FVector Across = Up.Cross(Gaze).GetSafeNormal(UE_SMALL_NUMBER,GetActorRightVector());
	const FVector Horizontal = Across.Cross(Up);
	if (AnimateReceiver())
	{
		const FVector EyePoint = InteractionHeadCm();
		const double ViewPitch = FMath::Asin(FMath::Clamp(Gaze.Dot(Up),-1.,1.));
		const auto P = SpaceReceiverMotion::Pose(Meter.Raise, ViewPitch, Meter.Time, GetVelocity().Size(),
			FMath::Lerp(Meter.Moment*.22,1.,Meter.Reading),
			FMath::SmoothStep(0.,1.,static_cast<double>(ThirdPersonBlend01)),
			FMath::Tan(FMath::DegreesToRadians(.5*FSpaceOptions::Get().View)),
			ScannerArm(*GetMesh(),false,EyePoint,Horizontal,Across,Up),
			ScannerArm(*GetMesh(),true,EyePoint,Horizontal,Across,Up));
		const FVector Screen = -Horizontal*FMath::Cos(P.Incline) + Up*FMath::Sin(P.Incline);
		const auto Orient = FQuat(Screen,P.Roll)*FRotationMatrix::MakeFromZX(Screen,Across).ToQuat();
		const FVector Centre = EyePoint + Horizontal*P.Front + Across*P.Side + Up*P.Height;
		State.ScannerInActor = FTransform(Orient,Centre).GetRelativeTransform(GetActorTransform());
		State.ScannerGrip = static_cast<float>(Meter.Lift.Grip());
		State.ScannerPress = static_cast<float>(Meter.Lift.Press());
		State.ScannerDial = static_cast<float>(Meter.Lift.Dial());
		State.bOperateScanner = true;
		Scanner->SetRelativeTransform(State.ScannerInActor);
		if (Scanner->IsVisible() != Meter.Lift.Visible()) { Scanner->SetVisibility(Meter.Lift.Visible(),true); }
		return;
	}
	const double Tilt = FMath::Clamp(FMath::Asin(FMath::Clamp(Gaze.Dot(Up),-1.,1.)), -.96, .70);
	const FVector Ahead = Horizontal*FMath::Cos(Tilt) + Up*FMath::Sin(Tilt);
	const FVector High = Ahead.Cross(Across);
	const double Lift = Meter.Raise;
	const double Step = FMath::Clamp(GetVelocity().Size()/250.,0.,1.);
	const double Breathe = FMath::Sin(Meter.Time*2.76);
	const double Settle = FMath::Sin(Meter.Time*16.) * FMath::Exp(-Meter.Time*4.5);
	const double Stroke = Step*FMath::Sin(Meter.Time*8.63);
	const double Retreat = FMath::Lerp(Meter.Moment*.22,1.,Meter.Reading);
	// At the eye keep the whole display in frame, even in the close
	// inspection view. From outside let the arms fall closer to the torso.
	const double External = FMath::SmoothStep(0.,1.,static_cast<double>(ThirdPersonBlend01));
	const double Drop = 8.48 - 7.54*Retreat + External*(5.15+2.48*Retreat);
	const FVector Centre = InteractionHeadCm()
		+ Ahead*(40.8 - 15.*(1.-Lift) - 2.7*Retreat - 3.8*External + .27*Breathe)
		+ Across*(.40*Stroke + .22*Breathe)
		- High*(Drop + .15*Breathe + .46*Stroke*Stroke)
		- Up*(1.-Lift)*32.;
	const FVector Normal = (-Ahead + High*(.47-.30*Retreat+.7*(1.-Lift))).GetSafeNormal();
	const FQuat Axes = FRotationMatrix::MakeFromZX(Normal,Across).ToQuat();
	const FQuat Bank(Normal,.012*Breathe + .012*Stroke + .08*Settle);
	const FTransform Frame(Bank*Axes,Centre);
	State.ScannerInActor = Frame.GetRelativeTransform(GetActorTransform());
	State.ScannerGrip = static_cast<float>(FMath::SmoothStep(0.,.62,Lift));
	State.ScannerPress = static_cast<float>(Meter.Moment);
	Scanner->SetRelativeTransform(State.ScannerInActor);
	if (Scanner->IsVisible() != (Lift > .27)) { Scanner->SetVisibility(Lift>.27,true); }
}
