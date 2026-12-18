#include "SpaceShipReturn.h"

#include "PlanetActor.h"
#include "SpaceShip.h"
#include "SpaceShipSky.h"

namespace
{
	planet::Vec3d GuidanceAxes(const FVector& A)
	{
		return {A.X,A.Y,A.Z};
	}

	FVector DisplayAxes(const planet::Vec3d& A)
	{
		return {A.x,A.y,A.z};
	}
}

const TCHAR* FSpaceReturnChart::Instruction() const
{
	using spaceflight::arrival::Advice;
	if (Guidance.Vertical) { return TEXT("VERTICAL DESCENT"); }
	switch (Guidance.Mode)
	{
	case Advice::Engines:     return TEXT("CHECK ENGINES");
	case Advice::LeaveCruise: return TEXT("EXIT CRUISE");
	case Advice::Turn:        return Guidance.HeadingRad>0. ? TEXT("TURN RIGHT") : TEXT("TURN LEFT");
	case Advice::Depart:      return TEXT("CLIMB OUT");
	case Advice::Coast:       return TEXT("COAST");
	case Advice::Entry:       return TEXT("ENTRY");
	case Advice::Glide:       return TEXT("GLIDE");
	case Advice::Brake:       return TEXT("BRAKE");
	case Advice::Climb:       return TEXT("PULL UP");
	case Advice::GoAround:    return TEXT("GO AROUND");
	case Advice::Settle:      return TEXT("HOVER");
	case Advice::CallTower:   return TEXT("COM   /   REQUEST PAD");
	case Advice::Hold:        return TEXT("HOLD   /   PAD BUSY");
	case Advice::Slot:        return TEXT("COM   /   LAND");
	case Advice::Survey:      return TEXT("GEAR   /   SURVEY");
	default:                  return TEXT("STANDBY");
	}
}

bool FSpaceReturnChart::Urgent() const
{
	using spaceflight::arrival::Advice;
	return Guidance.Mode==Advice::Brake || Guidance.Mode==Advice::Climb
		|| Guidance.Mode==Advice::GoAround || Guidance.Mode==Advice::Hold
		|| Guidance.Mode==Advice::Engines || Guidance.Mode==Advice::LeaveCruise;
}

void ASpaceShip::SetReturnGuidance(const bool bEnable)
{
	if (!ReturnRoute || !Pilot) { return; }
	if (bEnable && (Circuit || bLanded || bAutoLand || Jump != EJump::None || !ReturnRoute->Available()
		|| !bPowerPlantOnline || IsWrecked() || !Planet || ReturnRoute->Host.Get()!=Planet.Get()))
	{
		return;
	}
	ReturnRoute->bActive = bEnable;
	ReturnRoute->Computer = {};
	ReturnRoute->Chart.Guidance = {};
	if (bEnable)
	{
		Say(TEXT("RETURN   /   ")+ReturnRoute->Chart.Destination+TEXT("     MANUAL FLIGHT"));
	}
	else
	{
		Say(TEXT("RETURN ENDED"));
	}
}

void ASpaceShip::TickReturnGuidance(const spaceflight::Environment& Env, const double Dt, const FVector& BeforeCm)
{
	if (!Planet || bLanded || Jump!=EJump::None || IsWrecked())
	{
		ReturnRoute.Reset();
		return;
	}
	if (!Pilot)
	{
		if (ReturnRoute) { ReturnRoute->bActive = false; }
		return;
	}
	const FVector OriginCm = Planet->GetActorLocation();
	const double RadiusM = Planet->Terrain().radiusM();
	const auto SurfacePort = [this,&OriginCm,RadiusM](const FPad& P)
	{
		const FVector Offset = (P.CentreCm-OriginCm)*.01;
		return FMath::Abs(Offset.Size()-RadiusM)<20000. && FVector::DotProduct(P.Up,Offset.GetSafeNormal())>.85
			&& ReadPad(P).Fits();
	};
	const auto TargetPad = [this,&OriginCm](const int32 Slot)
	{
		const FPad& P = Pads[Slot];
		ReturnRoute->PadIndex = Slot;
		ReturnRoute->FeetM = (P.CentreCm-OriginCm)*.01;
		ReturnRoute->Chart.Destination = P.Callsign().ToUpper();
		if (ReturnRoute->Chart.Destination.IsEmpty()) { ReturnRoute->Chart.Destination = TEXT("SURFACE PAD"); }
	};
	// Use the last contact position before the first frame of flight.
	// An airborne spawn has no recorded takeoff. In that case choose the
	// nearest compatible surface port once, never a station overhead.
	if (!ReturnRoute || bWasLanded || ReturnRoute->Host.Get()!=Planet.Get()
		|| ReturnRoute->WorldIndex!=Planet->SystemPlace || (!ReturnRoute->Available() && ReturnRoute->PadCount!=Pads.Num()))
	{
		ReturnRoute = MakeShared<FSpaceReturnRoute>();
		ReturnRoute->Host = Planet;
		ReturnRoute->WorldIndex = Planet->SystemPlace;
		ReturnRoute->PadCount = Pads.Num();
		const FVector LiftM = (BeforeCm-OriginCm)*.01;
		const bool bSurface = bWasLanded && FMath::Abs(LiftM.Size()-RadiusM)<20000.;
		double BestM = TNumericLimits<double>::Max();
		int32 Best = INDEX_NONE;
		for (int32 I=0; I<Pads.Num(); ++I)
		{
			const FPad& P = Pads[I];
			const double DistanceM = FVector::Dist(P.CentreCm,BeforeCm)*.01;
			if (DistanceM>=BestM || (bSurface ? DistanceM>FMath::Max(9.,P.SizeM*.72) : P.bTaken)) { continue; }
			if (!SurfacePort(P)) { continue; }
			BestM = DistanceM;
			Best = I;
		}
		if (Best!=INDEX_NONE) { TargetPad(Best); }
		else if (bSurface)
		{
			ReturnRoute->FeetM = LiftM-LiftM.GetSafeNormal()*StandM();
			ReturnRoute->Chart.Destination = TEXT("LAST LIFTOFF");
		}
		ReturnRoute->bLiftoff = bSurface;
	}
	auto& Route = *ReturnRoute;
	if (!Route.bActive) { return; }
	if (bAutoLand || Circuit)
	{
		Route.bActive = false;
		return;
	}

	// Reserving another pad on COM overrides the original lift mark.
	// The director never contacts the controller or acquires a slot.
	if (LandingSlotSec>0. && (!Pads.IsValidIndex(Route.PadIndex) || !HoldsPad(Pads[Route.PadIndex].CentreCm)))
	{
		const int32 Idx = Pads.IndexOfByPredicate([this](const FPad& P){ return HoldsPad(P.CentreCm); });
		if (!Pads.IsValidIndex(Idx) || !SurfacePort(Pads[Idx])) { Route.bActive = false; return; }
		TargetPad(Idx);
		Route.Computer = {};
	}
	const double Begin = FPlatformTime::Seconds();
	const FVector PositionM = (GetActorLocation()-OriginCm)*.01;
	spaceflight::arrival::Sample Report;
	Report.HereM = GuidanceAxes(PositionM);
	Report.GroundM = GuidanceAxes(Route.FeetM);
	Report.Nose = GuidanceAxes(GetActorForwardVector());
	Report.Right = GuidanceAxes(GetActorRightVector());
	Report.Roof = GuidanceAxes(GetActorUpVector());
	Report.VelocityMps = GuidanceAxes(VelocityCm*.01);
	Report.TopM = Planet->Visual().Atmo.AtmoHeightKm*1000.;
	Report.SeaLevelDensity = spaceflight::AirAtDatum(Planet->Visual());
	Report.TerrainRadiusM = RadiusM;
	Report.Port = Pads.IsValidIndex(Route.PadIndex);
	Report.WithinRadio = Report.Port && FVector::Dist(PositionM,Route.FeetM)<PadReachCm*.01;
	Report.Occupied = Report.Port && Pads[Route.PadIndex].bTaken;
	Report.Cleared = LandingSlotSec>0.;
	Report.Cruise = bCruise;
	Report.TerrainAlert = TerrainTrace.Live && TerrainTrace.Warning==spaceflight::profile::Alert::PullUp;
	auto Flying = Env;
	Flying.Landed = false;
	Route.Computer.Update(Dt,Report,Flying,Flight);

	auto& ChartData = Route.Chart;
	ChartData.Guidance = Route.Computer.Now;
	ChartData.SpeedMps = SpeedMps();
	const FVector Vertical = PositionM.GetSafeNormal();
	FVector Forward = FVector::VectorPlaneProject(GetActorForwardVector(),Vertical).GetSafeNormal();
	if (Forward.IsNearlyZero()) { Forward = FVector::CrossProduct(GetActorRightVector(),Vertical).GetSafeNormal(); }
	const FVector Right = FVector::CrossProduct(Vertical,Forward);
	const auto Horizontal = [&Forward,&Right](const FVector& V)
	{
		return FVector2D(FVector::DotProduct(Forward,V),FVector::DotProduct(Right,V));
	};
	ChartData.AlongM = Horizontal(DisplayAxes(ChartData.Guidance.ApproachM));
	const FVector Stop = DisplayAxes(ChartData.Guidance.BrakedAtM);
	ChartData.StopM = Horizontal(Stop);
	ChartData.FallM = -FVector::DotProduct(Stop,Vertical);
	Route.ElapsedMs = (FPlatformTime::Seconds()-Begin)*1000.;
}
