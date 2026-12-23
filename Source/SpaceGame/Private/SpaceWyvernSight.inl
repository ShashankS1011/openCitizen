// Optics over the Wyvern's clear windscreen, within SpaceInstruments.
// Put reminders and persistent system data on the displays below. Keep
// only the pilot's flying cues and changes of state over the landscape.
bool ClearWindscreen(const ASpaceShip& Ship)
{
	return !Ship.IsThirdPersonCamera() && Ship.HasWyvernFaceplate() && Ship.ShipViewBlendAlpha()<.25f;
}

// Nothing over the flight view is boxed, in the seat or behind the ship. (-PriorFlightHud: the framed read-outs outside.)
bool OpenView(const ASpaceShip& Ship)
{
	return ClearWindscreen(Ship) || !PriorFlightHud();
}

// The collimated marks end at the projected coaming. Use the same
// projection as the sight to account for head travel, pitch and zoom.
// The points follow the shoulder seal, demister lid and FLOW instrument
// across the forward view, in ship centimetres from port to starboard.
struct FWyvernAperture
{
	static constexpr int32 Count=10;
	FVector2D Edge[Count];
	bool bActive=false;

	FWyvernAperture(bool bInside,const FTransform& Hull,TFunctionRef<bool(const FVector&,FVector2D&)> Project)
	{
		if (!bInside) { return; }
		static const FVector Sill[Count]={
			{812.,-136.,122.2},{834.,-118.,116.1},{809.,-79.,112.8},{798.,-51.,111.3},{763.,-10.,117.8},
			{763.,10.,117.8},{798.,51.,111.3},{809.,79.,112.8},{834.,118.,116.1},{812.,136.,122.2}
		};
		for (int32 I=0; I<Count; ++I)
		{
			if (!Project(Hull.TransformPosition(Sill[I]),Edge[I]) || (I>0 && Edge[I].X<=Edge[I-1].X)) { return; }
		}
		bActive=true;
	}

	double Gap(const FVector2D& P) const
	{
		for (int32 I=1; I<Count; ++I)
		{
			const auto& A=Edge[I-1];
			const auto& B=Edge[I];
			if (P.X<=B.X)
			{
				const double T=FMath::Max(0.,(P.X-A.X)/(B.X-A.X));
				return A.Y+T*(B.Y-A.Y)-P.Y;
			}
		}
		return Edge[Count-1].Y-P.Y;
	}

	float Visibility(const FVector2D& A,const FVector2D& B,double Inset) const
	{
		if (!bActive) { return 1.f; }
		double Room=FMath::Min(Gap(A),Gap(B));
		// The closest point can be in the middle of a rung, over the
		// centre gauge. Between the breaks both segments are straight.
		if (FMath::Abs(B.X-A.X)>.01)
		{
			for (const auto& P : Edge)
			{
				const double T=(P.X-A.X)/(B.X-A.X);
				if (T>0. && T<1.) { Room=FMath::Min(Room,P.Y-A.Y-T*(B.Y-A.Y)); }
			}
		}
		return static_cast<float>(FMath::SmoothStep(Inset+2.,Inset+21.,Room));
	}
};

void SightText(const FP& P,const FString& Text,float X,float Y,float Size,const FLinearColor& Ink,
	FP::EAlign Align=FP::Left,FP::EStyle Style=FP::Bold,int32 Tracking=0)
{
	// Outline type locally. A flat backing would obscure the landing
	// lights and small silhouettes in the same part of the windscreen.
	const auto Drop=Fade(FlightShade,Ink.A);
	P.Text(Text,X-1,Y-1,Size,Drop,Align,Style,Tracking);
	P.Text(Text,X+1,Y+1,Size,Drop,Align,Style,Tracking);
	P.Text(Text,X,Y,Size,Ink,Align,Style,Tracking);
}

void SightWing(const FP& P,float X,float Y,float Sign,const FLinearColor& Ink)
{
	FlightLine(P,{X,Y-10},{X-Sign*6,Y},Ink,2.f);
	FlightLine(P,{X-Sign*6,Y},{X,Y+10},Ink,2.f);
	for (float Dir : {-1.f,1.f})
	{
		FlightLine(P,{X,Y+Dir*14},{X,Y+Dir*29},Ink,1.4f);
		FlightLine(P,{X,Y+Dir*35},{X,Y+Dir*38},Ink,1.4f);
	}
}

void WindshieldReadouts(const FP& P,const ASpaceShip& Ship,float CX,float CY,double Altitude,bool bNearHome,const FVector& Up)
{
	const auto& Flight=Ship.Handling();
	const double Speed=Ship.SpeedMps();
	const bool bHover=Flight.Precision;
	const bool bCruise=Ship.IsCruising();
	const bool bDrift=Ship.IsDecoupled() && !Ship.IsAutoLanding();
	const bool bHeld=Flight.HoldMps>0.;
	const bool bApproach=Ship.IsGearGoingDown() && Ship.LandingGapM()<120.;
	const bool bHeight=bNearHome || Altitude<Ship.ClearanceM()*1.5;
	const double Range=bApproach ? Ship.LandingGapM() : bHeight ? Altitude : Ship.ClearanceM();
	const double Climb=FVector::DotProduct(Ship.Velocity(),bApproach && !bNearHome ? Ship.GetActorUpVector() : Up)*.01;
	const bool bSink=!Ship.IsAutoLanding() && Climb<-8. && Ship.LandingGapM()<-Climb*2.;
	const bool bHazard=Ship.GroundProfile().Live && Ship.GroundProfile().Warning!=spaceflight::profile::Alert::Clear;
	const float Side=FMath::Min(CX*.391f,350.f);
	const float L=CX-Side, R=CX+Side;
	// Outside, clear of the wings and the tail.
	const float Y=CY-47.f-85.f*FMath::Clamp(Ship.ShipViewBlendAlpha(),0.f,1.f);
	const auto& Drive=bHover || Flight.Flaring ? FlightPath : bCruise || Flight.Braking || bDrift ? Amber : Glass;
	const auto& Vertical=bSink || bHazard ? Amber : Glass;
	const float Scale=FMath::Clamp((CX-Side-34.f)/207.f,.57f,1.f);

	if (Ship.IsLanded())
	{
		if (Ship.NavigatorInTransit()) { return; } // the departure interlock appears under the sight
		// The keys are in the strip at the top, and the open ramp is on the starboard display. Only a ramp on the move
		// is worth words over the view.
		if (Ship.HasRampDoor() && !Ship.IsRampShut() && !Ship.IsRampOpen())
		{
			SightText(P,Ship.IsRampGoingOpen() ? TEXT("RAMP OPENING") : TEXT("RAMP CLOSING"),L,Y,15.f,Amber,FP::Right,FP::Bold,65);
		}
		return;
	}

	if (!PriorFlightHud())
	{
		// Snow and sunlit cloud swallow thin light marks: a breath of shade under each side, with no edge to it.
		SpaceHudArt::Shade(P,L-150.f*Scale,Y-34.f,168.f*Scale,74.f,.17f,120.f);
		SpaceHudArt::Shade(P,R-18.f*Scale,Y-34.f,150.f*Scale,74.f,.17f,120.f);
	}
	SightWing(P,L+15,Y,-1.f,Drive);
	SightWing(P,R-15,Y,1.f,Vertical);
	const TCHAR* Mode=Ship.IsAutoLanding() ? TEXT("AUTO LAND") : bCruise ? TEXT("CRUISE") :
		bHover ? TEXT("HOVER") : Flight.Braking ? TEXT("BRAKE") : bDrift ? TEXT("DRIFT") :
		Flight.Flaring ? TEXT("FLARE") : bHeld ? TEXT("HOLD") : TEXT("ASSIST");
	const FString Flag=bHeld ? FString(Mode)+TEXT("   ")+SpaceInstruments::Speed(Flight.HoldMps)
		: bCruise ? FString::Printf(TEXT("%s   %.0f%%"),Mode,Ship.CruiseThrottle()*100.)
		: !bHover && Flight.Governor<.999 ? FString::Printf(TEXT("%s   LIM %.0f%%"),Mode,Flight.Governor*100.)
		: FString(Mode);
	SightText(P,Flag,L,Y-37.f,15.f*Scale,Drive,FP::Right,FP::Bold,70);
	SightText(P,bHover ? FString::Printf(TEXT("%.1f m/s"),Speed) : SpaceInstruments::Speed(Speed),L,Y-17,
		28.f*Scale,SpaceUi::Ink,FP::Right);
	const bool bTrim=bHover && Ship.HostileRangeM()>=1500. && Ship.HullLevel()>.31;
	if (bTrim)
	{
		HoverCompass(P,Ship,L-192.f,Y-51.f);
	}
	else
	{
		const float Wide=145.f*Scale;
		const float V=Y+25.f;
		const float Share=static_cast<float>(FMath::Clamp(bCruise ? Ship.CruiseThrottle() : Speed/FMath::Max(1.,Ship.TopSpeedMps()),0.,1.));
		const float At=L-Wide+Wide*Share;
		FlightLine(P,{L-Wide,V},{L,V},GlassDim,1.8f);
		if (!bCruise)
		{
			// Fine blue segment between 48 and 62 percent of rated speed.
			// The amber notch is the pilot's governor, independent of boost.
			const float Limit=L-Wide+Wide*static_cast<float>(Flight.Governor);
			FlightLine(P,{L-.52f*Wide,V},{L-.38f*Wide,V},Manoeuvre,4.f);
			P.Triangle({Limit,V+3},{Limit-4,V+9},{Limit+4,V+9},Amber);
		}
		FlightLine(P,{At,V-6},{At,V+5},SpaceUi::Ink,2.7f);
	}

	int32 Row=0;
	const bool bNearby=Ship.HostileRangeM()<20000.;
	const auto Vital=[&](const TCHAR* Label,double Share,const FLinearColor& Colour)
	{
		const float V=Y+(bTrim ? 103.f : 39.f)+Row*20;
		SightText(P,FString::Printf(TEXT("%s   %.0f%%"),Label,100.*Share),L,V,15*Scale,Colour,FP::Right,FP::Bold,46);
		++Row;
	};
	if (Flight.Boost>.05 || Flight.Reserve<.97 || Flight.Exhausted || Ship.CoolingLoop().Rapid)
	{
		Vital(Flight.Exhausted ? TEXT("COOL") : Ship.CoolingLoop().Rapid ? TEXT("RAPID") : TEXT("BOOST"),
			Flight.Reserve,Flight.Exhausted ? Amber : FlightLabel);
	}
	if (bNearby || Ship.Shield()<.94) { Vital(TEXT("SHIELD"),Ship.Shield(),Ship.Shield()<.38 ? Amber : FlightLabel); }
	if (bNearby || Ship.HullLevel()<.99) { Vital(TEXT("HULL"),Ship.HullLevel(),Ship.HullLevel()<.58 ? Amber : FlightLabel); }

	const TCHAR* Air=Flight.Density<.002 ? TEXT("SPACE") : Flight.Density<.18 ? TEXT("THIN AIR") :
		Flight.Wing>.5 ? TEXT("WING") : TEXT("ATMO");
	const FString Height=bApproach ? TEXT("GEAR AGL") : FString(bHeight ? TEXT("ALT    ") : TEXT("CLR    "))+Air;
	const FString Distance=bApproach && Range<10. ? FString::Printf(TEXT("%.1f m"),Range) : SpaceInstruments::Metres(Range);
	SightText(P,Height,R,Y-37,15*Scale,Vertical,FP::Left,FP::Bold,70);
	SightText(P,Distance,R,Y-17,28*Scale,bSink ? Amber : SpaceUi::Ink);
	const FString Rate=bHover ? FString::Printf(TEXT("%+.1f m/s"),FMath::Abs(Climb)<.05 ? 0. : Climb)
		: SpaceInstruments::Speed(FMath::Abs(Climb));
	if (FMath::Abs(Climb)>=.5 || bHover || bApproach)
	{
		const float Sign=Climb<0. ? -1.f : 1.f;
		const float End=Y+27-5*Sign;
		const float Base=Y+27+5*Sign;
		if (FMath::Abs(Climb)>=.05)
		{
			FlightLine(P,{R,Base},{R+6,End},Vertical,2.f);
			FlightLine(P,{R+6,End},{R+12,Base},Vertical,2.f);
		}
		SightText(P,bSink ? TEXT("SINK    ")+Rate : Rate,R+22,Y+17,17*Scale,Vertical);
	}
	const bool bGearAlert=Ship.HasMovingGear() && Ship.LandingGapM()<60. && !Ship.IsGearDown();
	const TCHAR* Gear=Ship.IsGearDown() ? TEXT("GEAR DOWN") : Ship.IsGearUp() ? TEXT("GEAR UP") :
		Ship.IsGearGoingDown() ? TEXT("EXTENDING") : TEXT("RETRACTING");
	if (bGearAlert || (Ship.HasMovingGear() && !Ship.IsGearUp())) { SightText(P,Gear,R,Y+40,15*Scale,bGearAlert ? Amber : FlightLabel); }
	const bool bAjar=Ship.HasRampDoor() && !Ship.IsRampShut();
	if (Ship.IsDark() || bAjar)
	{
		SightText(P,bAjar ? TEXT("RAMP UNSEALED") : TEXT("DARK"),R,Y+61,15*Scale,Amber);
	}
	else if (Ship.LandingSurvey().Live)
	{
		const auto State=Ship.LandingSurvey().Message;
		SightText(P,FieldCallout(State),R,Y+61,16*Scale,State==spaceflight::field::Status::Clear ? FlightPath : Amber);
	}
	else if (const auto& Heat=Ship.LeadingEdge(); Heat.Visible())
	{
		const bool bCold=Heat.Sheath<.026 && Heat.Skin>.08;
		SightText(P,FString::Printf(TEXT("%s   %.0f%%"),bCold ? TEXT("COOLING") : TEXT("SKIN"),Heat.Skin*100.),
			R,Y+61,15*Scale,bCold ? Glass : Amber);
	}
	else if (const double Wind=planet::length(Flight.WindMps); Wind>=.6 && (bApproach || bHover || Wind>=12. || Flight.Turbulence>.55))
	{
		const auto& Ink=Wind>18. || Flight.Turbulence>.65 ? Amber : FlightLabel;
		const double Angle=FMath::Atan2(Flight.WindMps.y,Flight.WindMps.x);
		Caret(P,{R+7,Y+70},7.f,static_cast<float>(FMath::RadiansToDegrees(Angle)),Ink);
		SightText(P,FString::Printf(TEXT("WIND  %.0f m/s"),Wind),R+22,Y+61,15*Scale,Ink);
	}
}
