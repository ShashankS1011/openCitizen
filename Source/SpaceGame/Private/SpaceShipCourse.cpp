#include "SpaceShipCourse.h"
#include "SpaceShipReturn.h"

#include "Engine/World.h"
#include "PlanetActor.h"
#include "SpaceCourseProjector.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"

FVector FSpaceShipCourse::ToWorld(const planet::Vec3d& LocalM) const
{
	return Anchor.TransformPositionNoScale(FVector(LocalM.x, LocalM.y, LocalM.z) * 100.);
}

planet::Vec3d FSpaceShipCourse::At(const FVector& WorldCm) const
{
	return Direction((WorldCm - Anchor.GetLocation()) * .01);
}

planet::Vec3d FSpaceShipCourse::Direction(const FVector& WorldVector) const
{
	const FVector Local = Anchor.InverseTransformVectorNoScale(WorldVector);
	return {Local.X, Local.Y, Local.Z};
}

void FSpaceShipCourse::BuildChart()
{
	ChartBase.bOrbit = Route.Vacuum;
	constexpr int32 Steps = FSpaceCourseChart::Steps;
	for (int32 I = 0; I < spaceflight::course::Legs; ++I)
	{
		for (int32 J = 0; J < Steps; ++J)
		{
			const double Sample = FMath::Lerp(Route.Rings[I].PaceSec, Route.Rings[I+1].PaceSec, double(J)/Steps);
			const auto P = Route.At(Sample).PositionM;
			ChartBase.Track[I*Steps+J] = FVector2D(P.x,P.y);
		}
	}
}

TSharedPtr<const FSpaceCourseChart> FSpaceShipCourse::Chart() const
{
	auto Out = MakeShared<FSpaceCourseChart>(ChartBase);
	const auto& Finish = Route.Rings[FMath::Min(Clock.Next,spaceflight::course::Legs)];
	Out->Aircraft = FVector2D(Aircraft.PositionM.x,Aircraft.PositionM.y);
	Out->Heading = FVector2D(Aircraft.Forward.x,Aircraft.Forward.y).GetSafeNormal();
	Out->Reference = FVector2D(Reference.PositionM.x,Reference.PositionM.y);
	Out->Trace = Recorder.Source;
	Out->Assistance = Recorder.Aid;
	Out->Corner = Corner;
	Out->Gate = Clock.Next;
	Out->ClimbM = Finish.CenterM.z-Aircraft.PositionM.z;
	Out->Split = Recorder.Behind(Clock);
	Out->Score = Clock.Score();
	Out->bReference = bReference;
	for (int32 I=0; I<spaceflight::course::Legs; ++I) { Out->Scores[I] = Clock.Results[I]; }
	return Out;
}

FString ASpaceShip::CourseBlocked() const
{
	if (ReturnRoute && ReturnRoute->bActive) { return TEXT("END RETURN FIRST"); }
	if (!Pilot || !Planet || bLanded || Clearance < 55.) { return TEXT("CLIMB ABOVE 55 M"); }
	if (bCruise || Jump != EJump::None || bAutoLand) { return TEXT("RETURN TO MANUAL FLIGHT"); }
	if (IsWrecked() || !bPowerPlantOnline || !bEnginesOnline || EnginePower() <= 0.) { return TEXT("ENGINES OFFLINE"); }
	if (HasRampDoor() && !IsRampShut()) { return TEXT("SEAL RAMP"); }
	if (SpeedMps() > 220.) { return TEXT("SLOW BELOW 220 M/S"); }
	return {};
}

void ASpaceShip::SetFlightCourse(const bool bStart)
{
	if (!bStart)
	{
		Circuit.Reset();
		Say(TEXT("COURSE CLOSED"));
		return;
	}
	const FString Blocked = CourseBlocked();
	if (!Blocked.IsEmpty())
	{
		Say(Blocked);
		return;
	}
	if (Circuit.IsValid())
	{
		if (!Circuit->InSurvey())
		{
			// Retry from the live ship's position. Keep the same terrain,
			// gates and personal best for this flight session.
			Circuit->bPersonalBest = false;
			Circuit->Clock.Stage(Circuit->Route, Circuit->At(GetActorLocation()));
			Circuit->Recorder.Stage({Circuit->Clock.LastM,Circuit->Direction(GetActorForwardVector()),
				Circuit->Direction(GetActorUpVector())});
			Circuit->bReference = false;
			Say(TEXT("LAP RESET     RETURN THROUGH START"));
		}
		return;
	}
	Circuit = MakeShared<FSpaceShipCourse>();
	FSpaceShipCourse& Run = *Circuit;
	Run.Host = Planet.Get();
	const FVector Vertical = Planet->UpAt(GetActorLocation());
	const FVector Heading = FVector::VectorPlaneProject(GetActorForwardVector(), Vertical)
		.GetSafeNormal(UE_SMALL_NUMBER, FVector::CrossProduct(GetActorRightVector(), Vertical).GetSafeNormal());
	const bool bUpper = Flight.Density < .075;
	const double GainM = FMath::Max(0., (bUpper ? 520. : 395.) - Clearance);
	const FVector Start = GetActorLocation() + (Heading * (bUpper ? 1380. : 975.) + Vertical * GainM) * 100.;
	Run.Anchor = FTransform(FRotationMatrix::MakeFromXZ(Heading, Vertical).ToQuat(), Start);
	Run.OnBody = Run.Anchor.GetRelativeTransform(Planet->GetActorTransform());
	Run.Route.Layout(bUpper, (Planet->SystemPlace & 1) != 0);
	Run.Projector = FSpaceCourseProjector::Create(*this);
}

// Sample one leg per frame below orbit, including both shoulders. The terrain
// model knows about sea level but not buildings or elevated landing platforms.
void ASpaceShip::SurveyCourse(FSpaceShipCourse& Run) const
{
	using planet::Vec3d;
	const int32 Leg = Run.Surveyed;
	const Vec3d A = Run.Route.Rings[Leg].CenterM;
	const Vec3d B = Run.Route.Rings[(Leg+1) % spaceflight::course::Legs].CenterM;
	const Vec3d Right = planet::normalized(planet::cross(Vec3d(0., 0., 1.), B-A));
	const double Half = Run.Route.Vacuum ? 190. : 126.;
	const FVector Vertical = Run.Anchor.GetUnitAxis(EAxis::Z);
	double Highest = -1.e9;
	FCollisionQueryParams Query(FName(TEXT("CircuitSurvey")), false, this);
	Query.AddIgnoredActor(Planet.Get());
	for (int32 I = 0; I <= 6; ++I)
	{
		const Vec3d Along = A + (B-A)*(I / 6.);
		for (int32 Lane = -1; Lane <= 1; ++Lane)
		{
			const FVector Point = Run.ToWorld(Along + Right*(Half * Lane));
			const FVector Ground = Planet->GroundUnder(Point);
			Highest = FMath::Max(Highest, Run.At(Ground).z);
			if (Lane == 0 && Clearance < 3300.)
			{
				FHitResult Hit;
				if (GetWorld()->SweepSingleByObjectType(Hit, Ground + Vertical*195000., Ground, FQuat::Identity,
					FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(static_cast<float>(Half*100.)), Query))
				{
					Highest = FMath::Max(Highest, Run.At(Hit.ImpactPoint).z);
				}
			}
		}
	}
	Run.Route.ClearLeg(Leg, Highest);
	++Run.Surveyed;
}

void ASpaceShip::TickFlightCourse(const double Dt)
{
	if (!Circuit.IsValid()) { return; }
	FSpaceShipCourse& Run = *Circuit;
	if (!Pilot || !Planet || Run.Host.Get() != Planet.Get() || IsWrecked() || !bPowerPlantOnline || !bEnginesOnline
		|| bCruise || bLanded || bAutoLand || Jump != EJump::None)
	{
		Circuit.Reset();
		return;
	}
	Run.Anchor = Run.OnBody * Planet->GetActorTransform();
	const planet::Vec3d HereM = Run.At(GetActorLocation());
	Run.Aircraft = {HereM,Run.Direction(GetActorForwardVector()),Run.Direction(GetActorUpVector())};
	if (Run.InSurvey())
	{
		if (Clearance > 12000.)
		{
			Run.Surveyed = spaceflight::course::Legs;
		}
		else
		{
			SurveyCourse(Run);
			if (Run.InSurvey()) { return; }
		}
		Run.Route.Build();
		const planet::Vec3d GateM = Run.Route.Rings[0].CenterM - HereM;
		if (GateM.x < 275. || GateM.z > GateM.x * .72)
		{
			Circuit.Reset();
			Say(TEXT("COURSE BLOCKED    CLIMB AND RETRY"));
			return;
		}
		Run.Clock.Stage(Run.Route, HereM);
		Run.Recorder.Stage(Run.Aircraft);
		Run.BuildChart();
		return;
	}

	// The benchmark follows the same air mass as the real pilot.
	const planet::Vec3d Ambient = Run.Direction(GetActorQuat().RotateVector(
		FVector(Flight.WindMps.x, Flight.WindMps.y, Flight.WindMps.z)));
	using EPass = spaceflight::course::Event;
	const EPass Passed = Run.Clock.Travel(Run.Route, Dt, HereM, Run.Aircraft.Up, Ambient);
	if (Run.Clock.TimedOut(Run.Route, HereM) ||
		(Run.Clock.Complete() && planet::length(HereM - Run.Route.Rings[0].CenterM) > 4400.))
	{
		Circuit.Reset();
		Say(TEXT("LEFT COURSE     FLIGHT LIMIT RELEASED"));
		return;
	}
	Run.Recorder.Tick(Dt,Run.Clock,Passed,Run.Aircraft);
	Run.bReference = Run.Recorder.Pilot(Run.Clock,Run.Route,Run.Reference);
	Run.Corner = spaceflight::course::ApproachCorner(Run.Route,Run.Clock,Run.Direction(Velocity()*.01),
		TopSpeedMps()*Flight.Governor,Power[Engines],EnginePower());
	if (Run.Projector) { Run.Projector->Tick(Run); }
	if (Passed == EPass::None) { return; }
	const bool bFinish = Passed == EPass::Finished;
	if (bFinish)
	{
		Run.bPersonalBest = Run.BestSec > 0. && Run.Clock.Score() < Run.BestSec;
		Run.BestSec = Run.BestSec > 0. ? FMath::Min(Run.BestSec, Run.Clock.Score()) : Run.Clock.Score();
	}
	const ESpaceMechSound Cue = bFinish ? ESpaceMechSound::PowerBootChime
		: Passed == EPass::Missed ? ESpaceMechSound::ElevatorChimeDown : ESpaceMechSound::ElevatorChimeUp;
	SpaceMechAudio::PlayOneShot(GetWorld(), Cue, GetActorLocation(), bFinish ? .52f : .34f, Passed == EPass::Matched ? 1.24f : 1.f);
}
