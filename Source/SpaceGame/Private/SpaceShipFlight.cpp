#include "SpaceShip.h"

#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceShipSky.h"

namespace
{
	// Unlike planet geodesy, both sides of this interface describe the same ship axes.
	planet::Vec3d BodyAxes(const FVector& V)
	{
		return {V.X, V.Y, V.Z};
	}

	FVector ShipAxes(const planet::Vec3d& V)
	{
		return FVector(V.x, V.y, V.z);
	}
}

void ASpaceShip::ResetHelm()
{
	VelocityCm = LastVelocityCm = TurnRate = HeadShift = FVector::ZeroVector;
	PilotHead = {};
	Throttle = ThrustNow = 0.0;
	bCruise = false;
	ResetClearance();
	Circuit.Reset();
	ReturnRoute.Reset();
	RadioShip.Reset();
	ScannedShip.Reset();
	Flight.CancelAssist();
	Flight.Boost = 0.0;
	EdgeHeat = {};
	TerrainTrace = {};
	TerrainAlert = {};
	ProfileTime = 0.;
	Survey = {};
	SurveyTime = LastSurveyMs = 0.;
	SurveyRest = 5.;
	ResetShipCameraState();
}

spaceflight::Environment ASpaceShip::FlightEnvironment() const
{
	spaceflight::Environment Env;
	const double Radius = Planet->Terrain().radiusM();
	const double Distance = FMath::Max(1.0, FVector::Distance(GetActorLocation(), Planet->GetActorLocation()) * 0.01);
	Env.Density = spaceflight::AirDensity(*Planet, Distance - Radius);
	Env.Gravity = Planet->SurfaceGravityCm * 0.01 * FMath::Square(Radius / Distance);
	Env.LimitMps = TopSpeedMps();
	Env.EnginePips = Power[Engines];
	Env.Cooling = FMath::Clamp(Systems.Rating(ESpaceBay::Cooler), 0.0, 1.5);
	Env.EnginePower = IsWrecked() ? 0.0 : EnginePower();
	Env.Agility = Class().Agility;
	Env.GroundGapM = GroundGapM;
	Env.RateLimit = BodyAxes(Class().TurnRate * (1.0 + 0.03 * PilotSkill));
	Env.Landed = bLanded;
	Env.Gear = HasMovingGear() && !IsGearUp();
	Env.Ramp = HasRampDoor() && !IsRampShut();
	if (bWyvernRefit && !bShell) { Induction.Apply(Env); }
	return Env;
}

double ASpaceShip::ReservePerSecond() const
{
	if (!Planet || IsWrecked() || !bPowerPlantOnline || !bEnginesOnline) { return 0.; }
	return Flight.RechargeRate;
}

spaceflight::HoverProjection ASpaceShip::HoverCue() const
{
	if (!Flight.Precision || !Planet || bLanded) { return {}; }
	const FVector Up = Planet->UpAt(GetActorLocation());
	const FVector Ahead = FVector::VectorPlaneProject(GetActorForwardVector(),Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up,Ahead);
	const FVector Speed = VelocityCm*.01;
	const planet::Vec3d LevelMps(Speed.Dot(Ahead),Speed.Dot(Right),Speed.Dot(Up));
	const auto& Footprint = LandingSurvey();
	const double Grade = Footprint.Live ? FMath::Tan(FMath::DegreesToRadians(FMath::Min(22.,Footprint.SlopeDeg))) : 0.;
	const planet::Vec3d Slope(Grade*FMath::Cos(Footprint.UphillRad),Grade*FMath::Sin(Footprint.UphillRad),0.);
	return spaceflight::PredictHover(Flight,LevelMps,GroundGapM,Slope,TurnRate.Z);
}

FVector ASpaceShip::FlyByWire(const FCommands& Commands, const spaceflight::Environment& Env, const double FrameDt,
	const double MotionDt, FQuat& Attitude)
{
	spaceflight::Controls Controls;
	Controls.Stick = {Commands.Forward, Commands.Right, Commands.Up};
	Controls.Rates = planet::Vec3d(-Commands.RollRad, -Commands.PitchRad, Commands.YawRad) * (1.0 / FrameDt);
	Controls.Boost = Commands.bBurn;
	Controls.Brake = Commands.bBrake;
	Controls.GearLocked = Pilot && IsGearDown();
	Controls.Decoupled = bDecoupled && Pilot;
	LastHelmControls = Controls;
	const bool CanHold = Pilot && !bLanded && !Controls.Decoupled && !Controls.Brake && Env.EnginePower > 0.0;
	if (Pilot)
	{
		const double Ahead = FVector::DotProduct(VelocityCm, Attitude.GetForwardVector()) * 0.01;
		Flight.SetSpeed(Commands.GovernorStep, CanHold && Commands.bToggleHold, Ahead, Env.LimitMps);
		if (Commands.bToggleHold)
		{
			Say(!CanHold ? TEXT("HOLD REQUIRES ASSISTED FLIGHT") : Flight.HoldMps > 0.0
				? FString::Printf(TEXT("HOLD  %.0f m/s"), Flight.HoldMps) : FString(TEXT("MANUAL THROTTLE")));
		}
	}
	else
	{
		Flight.CancelAssist();
	}
	const double PilotGovernor = Flight.Governor;
	if (!Pilot)
	{
		Flight.Governor = 1.0;
	}
	// Integrate the attitude at up to 1/120 second intervals. Each substep works
	// against the current body-frame velocity. Return a single displacement for
	// the existing swept collision and terrain contacts to resolve.
	const int32 Steps = FMath::Max(1, FMath::CeilToInt32(MotionDt * 120.0));
	const double H = MotionDt / Steps;
	const FVector LocalVertical = Planet->UpAt(GetActorLocation());
	spaceflight::Environment SubstepEnv = Env;
	FVector WorldWindMps = FVector::ZeroVector;
	if (!Env.Landed && Env.Density > .0001)
	{
		// Sample once in the storm's world frame, then rotate into the
		// changing ship frame along with gravity for each physics substep.
		const planet::Weather Air = Planet->WeatherAt(GetActorLocation());
		WorldWindMps = PlanetUnreal::Direction(Air.windMps);
		SubstepEnv.Turbulence = Air.turbulence;
	}
	FVector Travel = FVector::ZeroVector;
	const bool WasExhausted = Flight.Exhausted;
	for (int32 I = 0; I < Steps; ++I)
	{
		SubstepEnv.WindMps = BodyAxes(Attitude.UnrotateVector(WorldWindMps));
		const spaceflight::Impulse Step = spaceflight::Step(H, SubstepEnv, Controls, Flight,
			BodyAxes(Attitude.UnrotateVector(VelocityCm) * 0.01), BodyAxes(Attitude.UnrotateVector(LocalVertical)), BodyAxes(TurnRate));
		TurnRate = ShipAxes(Step.Rate);
		Attitude = (Attitude * FQuat::MakeFromRotationVector(ShipAxes(Step.RotationRad))).GetNormalized();
		const FVector DeltaV = Attitude.RotateVector(ShipAxes(Step.DeltaMps)) * 100.0;
		Travel += (VelocityCm + DeltaV * 0.5) * H;
		VelocityCm += DeltaV;
		ThrustNow = FMath::Lerp(ThrustNow, Step.Load, 1.0 - FMath::Exp(-6.0 * H));
	}
	Flight.Governor = PilotGovernor;
	if (Pilot && !WasExhausted && Flight.Exhausted)
	{
		Say(TEXT("BOOST DEPLETED   RELEASE SHIFT"));
	}
	return Travel;
}

FVector ASpaceShip::TerrainCrossingCm() const
{
	return Planet ? Planet->GetActorLocation()+CrossingFromPlanetCm : GetActorLocation();
}

void ASpaceShip::TickGroundProfile(const spaceflight::Environment& Env, const double Dt)
{
	using namespace spaceflight::profile;
	static const bool bEnabled = !FParse::Param(FCommandLine::Get(), TEXT("NoTerrainProfile"));
	LastProfileMs = 0.;
	const bool bFly = bEnabled && Pilot && bWyvernRefit && !bLanded && !bCruise && !bAutoLand && !bMovingChair
		&& Jump==EJump::None && bPowerPlantOnline && !IsWrecked() && !bMapOpen && !bTacticalMap;
	const FVector UpLocal = bFly ? Planet->UpAt(GetActorLocation()) : FVector::UpVector;
	const double Sink = -VelocityCm.Dot(UpLocal)*.01;
	if (!bFly || !Needed(SpeedMps(), Sink, GroundGapM, Env.Gear, LandingSlotSec>0. || DepartureSec>0., DeckGapM))
	{
		if (TerrainTrace.Live) { TerrainTrace = {}; TerrainAlert = {}; }
		ProfileTime = 0.;
		return;
	}
	ProfileTime += Dt;
	if (TerrainTrace.Live && ProfileTime < (TerrainTrace.Warning==Alert::Clear ? .148 : .091)) { return; }
	const double StartSeconds = FPlatformTime::Seconds();
	const FQuat Basis = GetActorQuat();
	const FVector Place = GetActorLocation();
	const double BellyM = StandM();
	spaceflight::Environment Now = Env;
	Now.WindMps = Flight.WindMps;
	Now.Turbulence = Flight.Turbulence;
	// All samples use the planet actor's own sea / bed policy, including
	// bodies with deep dry basins below the reference spheroid.
	TerrainTrace = Forecast(Now,LastHelmControls,Flight,BodyAxes(Basis.UnrotateVector(VelocityCm)*.01),
		BodyAxes(Basis.UnrotateVector(UpLocal)),BodyAxes(TurnRate),
		[&](const planet::Vec3d& Offset)
		{
			return Planet->HeightAboveGroundM(Place + Basis.RotateVector(ShipAxes(Offset))*100.)-BellyM;
		}, Env.EnginePower*Class().Speed*(.7+.15*Power[Engines]));
	TerrainTrace.Warning = TerrainAlert.Read(TerrainTrace.Warning,ProfileTime);
	// The probe reports clearance under the belly, while Place refers
	// to the cabin floor. Put the brackets at the surface itself.
	const FVector Crossing = Place + Basis.RotateVector(ShipAxes(TerrainTrace.CrossingM))*100.;
	CrossingFromPlanetCm = Crossing - Planet->GetActorLocation() - Planet->UpAt(Crossing)*BellyM*100.;
	LastProfileMs = (FPlatformTime::Seconds()-StartSeconds)*1000.;
	ProfileTime = 0.;
}
