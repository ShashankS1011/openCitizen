// Drawn on the two 34 x 22 cm touch surfaces. Their inboard upper
// corners are the part a pilot can read without looking down. Keep
// primary flight cues here and the switch banks under the sightline.
// Included in SpaceMfdDetail beside the shared page/button logic.
namespace Panorama
{
	// Linear RGBA8 at the glass. Large gradients in the lowest few
	// display codes produce false-colour bands under daylight exposure.
	// Laminate, recess and foreground each have their own solid value.
	const FLinearColor Pool(.001f,.004f,.0118f);
	const FLinearColor Deep(.001f,.004f,.008f);
	const FLinearColor Ice(.117f,.610f,.911f);
	const FLinearColor Teal(.036f,.644f,.493f);
	const FLinearColor Ink(.169f,.323f,.426f);
	const FLinearColor Track(.017f,.063f,.102f);
	const FLinearColor Dusk(.039f,.144f,.239f);
	const FLinearColor Seat(.004f,.016f,.028f);
	const FLinearColor Core(.339f,.792f,.948f);

#include "SpaceWyvernLettering.inl"

	FLinearColor Condition(float Level)
	{
		return Level < .25f ? MfdFault : Level < .57f ? MfdCaution : Ice;
	}

	void Bed(const FP& P)
	{
		P.Rect(0,0,1024,640,Pool);
		P.Rect(0,0,1024,58,Deep);
		P.Rect(24,58,976,2.f,Track);
		// Inset witness strokes cross the seam only at the two ends.
		for (float X : {17.f,1005.f})
		{
			P.Rect(X,15,2,21,Dusk);
			P.Rect(X,40,2,6,Ink);
			P.Rect(X,50,2,6,Ice);
		}
	}

	// A shallow, chamfered corner on a lit key, also used for the small
	// drive and hull readouts. No translucent fill over the text itself.
	void Facet(const FP& P,float X,float Y,float W,float H,float Cut,const FLinearColor& Tint)
	{
		P.Rect(X+Cut,Y,W-Cut*2,H,Tint);
		P.Rect(X,Y+Cut,Cut,H-Cut,Tint);
		P.Rect(X+W-Cut,Y,Cut,H-Cut,Tint);
		P.Triangle({X,Y+Cut},{X+Cut,Y},{X+Cut,Y+Cut},Tint);
		P.Triangle({X+W,Y+H-Cut},{X+W-Cut,Y+H},{X+W-Cut,Y+H-Cut},Tint);
	}

	void Control(const FP& P, const FSpaceMfdTelemetry& Tel, int32 PageIndex, const FString& Title,
		float X,float Y,float W,float H,const FLinearColor& Dye,bool bEnabled,bool bActive,bool bFocus)
	{
		const bool bHot = bEnabled && bFocus;
		const auto& Accent = !bEnabled ? MfdOffline : Dye==MfdGreen ? Teal : Dye==MfdNominal ? Ice : Dye;
		const auto& Value = bHot ? MfdActive : Accent;
		const auto& InkCol = !bEnabled ? MfdOffline : bHot || bActive ? MfdActive : Ink;
		const float End = X+W;
		const float Base = Y+H;
		const FPrint Type(P,Tel);
		if (PageIndex>=0)
		{
			const auto& Label = bActive ? Deep : bHot ? MfdActive : Ink;
			if (bHot || bActive)
			{
				Facet(P,X+3,Y+2,W-6,H-4,8,bActive ? Core : Track);
				P.Rect(X+4,Base+1,W-21,2,bHot ? MfdActive : Ice);
			}
			else { P.Rect(End+2,Y+15,1.5f,13,Track); }
			if (Type.Ink)
			{
				Type.Stamp(48+PageIndex,X+25,Y+11,18,22,bActive ? Deep : bHot ? Ice : Ink);
			}
			Type.Print(Title,X+W*.5f+(Type.Ink ? 13.f : 0.f),Y+14.5f,15.f,Label,FP::Centre,.19f,68.f);
			return;
		}

		if (bHot || bActive)
		{
			Facet(P,X,Y+1,W,H-4,8,MfdTint(bHot ? Ice : Accent,bHot ? .076f : .033f));
		}
		P.Rect(X,Base-2.f,W-(bHot || bActive ? 8.f : 0.f),2.f,bHot ? Ice : Track);
		const float Middle = Y+H*.5f;
		if (bHot || bActive)
		{
			P.Triangle({X+5,Middle-6},{X+11,Middle},{X+5,Middle+6},Value);
			if (bHot)
			{
				P.Line(End-12,Y+3,End-3,Y+3,Ice,2.2f);
				P.Line(End-3,Y+3,End-3,Y+12,Ice,2.2f);
			}
		}
		else { P.Rect(X+5,Middle-2,5,4,bEnabled ? Ink : Track); }
		FString Name, Reading;
		if (!Title.Split(TEXT(": "),&Name,&Reading))
		{
			Type.Legend(Title.ToUpper(),X+18,Y,W-29,H,H>72.f ? 17.f : 14.5f,bEnabled ? MfdActive : MfdOffline,FP::Centre);
		}
		else if (W >= 318.f)
		{
			const float LabelW = FMath::Clamp(14.f*FPrint::SpanOf(Name,.156f),W*.27f,W*.58f);
			Type.Legend(Name,X+24,Y,LabelW,H,14.f,InkCol);
			Type.Legend(Reading,X+40+LabelW,Y,W-58-LabelW,H,17.f,Value,FP::Right);
		}
		else
		{
			Type.Legend(Name,X+22,Y+4,W-31,H*.39f,12.5f,InkCol);
			Type.Legend(Reading,X+22,Y+H*.405f,W-31,H*.47f,17.f,Value);
		}
	}

	void Section(const FP& P,float X,float W,const TCHAR* Caption,const FString& Info,const FLinearColor& Colour=Ice)
	{
		P.Line(X,297,X+24,297,Colour,3.f);
		P.Line(X+26,297,X+32,291,Colour,2.f);
		P.Line(X+37,291,X+W,291,MfdLine,2.f);
		P.Text(Caption,X+2,305,16,Ink,FP::Left,FP::Bold,114);
		MfdFitLabel(P,Info,X+W*.461f,301,W*.539f,27,16,Colour,FP::Right);
	}

	// The twenty engraved divisions remain visible as levels fall. The
	// short travelling line is continuous, including between divisions.
	void Ribbon(const FPrint& Type,float X,float Y,float W,const TCHAR* Label,float Value,const FLinearColor& Colour)
	{
		const FP& P=Type.P;
		const float Level=FMath::Clamp(Value,0.f,1.f);
		const float Edge=X+W*Level;
		Type.Print(Label,X,Y+7,14.f,Ink);
		Type.Print(FString::Printf(TEXT("%.0f"),100.f*Level),X+W-17,Y,22.f,MfdActive,FP::Right);
		Type.Print(TEXT("%"),X+W,Y+8,14.f,Colour,FP::Right);
		P.Rect(X,Y+32,W,7,Track);
		if (Level>.001f)
		{
			P.Rect(X,Y+32,Edge-X,7,MfdTint(Colour,.55f));
			P.Rect(X,Y+32,Edge-X,2,Colour);
		}
		for (int32 I=1; I<20; ++I)
		{
			const float U=X+W*I*.05f;
			const bool bMajor=I%5==0;
			P.Line(U-2,Y+39,U+1,Y+32,Pool,bMajor ? 3.5f : 1.8f);
			if (bMajor) { P.Line(U+2,Y+29,U+3,Y+27,Ink,2.f); }
		}
		if (Level>.001f) { P.Rect(Edge-2,Y+29,3.f,13,Colour); }
	}

	FString SpeedReading(float Speed)
	{
		return Speed < 9999.5f ? FString::Printf(TEXT("%.0f"),Speed) : FString::Printf(TEXT("%.1fK"),Speed*.001f);
	}

	// Draw from a quoted azimuth at the top of the case. Every small
	// stroke is anchored to the same bearing as its live pointer.
	struct FRose
	{
		float X,Y;
		FVector2D At(float Degrees,float Radius) const
		{
			const float A=FMath::DegreesToRadians(Degrees);
			return FVector2D(X+FMath::Sin(A)*Radius,Y-FMath::Cos(A)*Radius);
		}
		void Notch(const FP& P,float A,float Start,float End,const FLinearColor& Dye,float Width) const
		{
			P.Line(At(A,Start),At(A,End),Dye,Width);
		}
	};

	void Velocity(const FPrint& Type,const FSpaceMfdTelemetry& Tel)
	{
		const FP& P=Type.P;
		constexpr float X=739, Y=176, Radius=89, Start=-135.f, Travel=270.f;
		const FRose Ring{X,Y};
		const float Governor=Tel.bFineHover ? 1.f : Tel.Governor01;
		const float Scale=FMath::Max(1.f,Tel.FlightLimitMps);
		const float Factor=FMath::Clamp(Tel.SpeedMps/Scale,0.f,1.f);
		const float Tip=Start+Travel*Factor;
		const bool bOver=Tel.SpeedMps>Scale*Governor+1.f;
		const auto& Colour=bOver ? MfdCaution : Ice;
		const bool bHold=Tel.HoldMps>0.f;
		const float Stop=Start+Travel*Governor;

		// Speed on the outer arc, governor stop on the inside. The
		// electric-blue range shares its calibration with the turn cue.
		P.Arc(X,Y,Radius,Track,8.f,Start,Start+Travel);
		if (Factor>.001f) { P.Arc(X,Y,Radius,Colour,7.f,Start,Tip); }
		P.Arc(X,Y,Radius-11.f,Track,1.7f,Start,Start+Travel);
		if (!Tel.bFineHover)
		{
			P.Arc(X,Y,Radius-11.f,{.04f,.333f,.967f},4.f,Start+Travel*.48f,Start+Travel*.62f);
		}
		for (int I=0; I<=50; ++I)
		{
			const float At=Start+Travel*I/50.f;
			const bool bMajor=I%5==0;
			Ring.Notch(P,At,Radius+7,Radius+(bMajor ? 15.f : 10.f),
				bMajor ? Ink : Dusk,bMajor ? 2.7f : 1.7f);
			if (bMajor && I && I<50) { Ring.Notch(P,At,Radius-4,Radius+4,Deep,2.2f); }
		}
		Ring.Notch(P,Tip,Radius-10,Radius+9,MfdActive,3.f);
		P.Triangle(Ring.At(Tip,Radius+9),Ring.At(Tip-3.f,Radius+16),Ring.At(Tip+3.f,Radius+16),MfdActive);
		P.Triangle(Ring.At(Stop,Radius-5),Ring.At(Stop-4.5f,Radius-18),Ring.At(Stop+4.5f,Radius-18),MfdCaution);
		if (bHold)
		{
			const float Mark=Start+Travel*FMath::Clamp(Tel.HoldMps/Scale,0.f,1.f);
			Ring.Notch(P,Mark,Radius-21,Radius-11,Teal,4.f);
		}

		// The far port tab sits outside the normal forward cone.
		// A second page mark is cut into the top of this scale.
		Type.Print(TEXT("PWR"),X,112,12,Ice,FP::Centre,.26f);
		Type.Print(SpeedReading(Tel.SpeedMps),X,138,41,bOver ? MfdCaution : MfdActive,FP::Centre,.12f,131);
		Type.Print(TEXT("M/S"),X,193,14.f,Core,FP::Centre,.20f);
		for (float Sign : {-1.f,1.f})
		{
			P.Line(X+Sign*31,200,X+Sign*47,200,Dusk,1.8f);
			P.Line(X+Sign*47,200,X+Sign*54,193,Ice,1.8f);
			P.Line(X+Sign*51,228,X+Sign*57,234,Track,2.f);
		}
		const TCHAR* Mode=Tel.bFineHover ? TEXT("HOVER") : bHold ? TEXT("HOLD") :
			Tel.bCoupledFlight ? TEXT("ASSIST") : TEXT("DRIFT");
		Type.Print(Mode,X,232,14.f,Tel.bCoupledFlight ? Core : MfdCaution,FP::Centre,.19f,84);

		Type.Print(Tel.bFineHover ? TEXT("HOVER") : TEXT("LIMIT"),992,94,14.f,Ink,FP::Right);
		Type.Print(SpeedReading(Tel.FlightLimitMps*Governor),992,119,26.f,bOver ? MfdCaution : Core,FP::Right,.16f,133);
		Type.Print(bHold ? TEXT("HOLD") : TEXT("DIAL"),992,179,14.f,Ink,FP::Right);
		Type.Print(bHold ? SpeedReading(Tel.HoldMps) : FString::Printf(TEXT("%.0f%%"),100.f*Tel.Governor01),
			992,203,20.f,bHold ? Teal : Ink,FP::Right,.16f,132);
		P.Rect(869,161,123,1.7f,Track);
		P.Rect(983,161,9,1.7f,bOver ? MfdCaution : Dusk);
	}

	void Distribution(const FP& P,const FSpaceMfdTelemetry& Tel)
	{
		const FVector2D Corners[]={{157,122},{76,233},{238,233}};
		const FLinearColor Pigment[]={Ice,Ink,Teal};
		const TCHAR* Names[]={TEXT("ENG"),TEXT("WEP"),TEXT("SHD")};
		const float Sum=FMath::Max(1,Tel.PowerPips[0]+Tel.PowerPips[1]+Tel.PowerPips[2]);
		const auto Where=(Corners[0]*Tel.PowerPips[0]+Corners[1]*Tel.PowerPips[1]+Corners[2]*Tel.PowerPips[2])/Sum;
		P.Triangle(Corners[0],Corners[1],Corners[2],Seat);
		for (int32 I=0; I<3; ++I)
		{
			const auto A=Corners[I], B=Corners[(I+1)%3], C=Corners[(I+2)%3];
			for (double T : {1./3.,2./3.}) { P.Line(A+(B-A)*T,A+(C-A)*T,Track,1.5f); }
			P.Line(A,B,Dusk,2.f);
			P.Line(A,Where,Pigment[I],2.f);
			P.Disc(A.X,A.Y,4.f,Pigment[I]);
			P.Text(FString::Printf(TEXT("%s   %d"),Names[I],Tel.PowerPips[I]),A.X,!I ? 86 : 244,19,
				Tel.PowerPips[I]>=4 ? MfdActive : Pigment[I],FP::Centre,FP::Bold,32);
		}
		P.Disc(Where.X,Where.Y,10.f,Pool);
		P.Arc(Where.X,Where.Y,11.f,Ice,2.1f);
		P.Disc(Where.X,Where.Y,4.f,MfdActive);
	}

	void Drive(const FP& P,const FSpaceMfdTelemetry& Tel)
	{
		const FPrint Type(P,Tel);
		Distribution(P,Tel);
		Ribbon(Type,316,86,254,TEXT("BOOST"),Tel.BoostReserve01,Tel.BoostReserve01<.2f ? MfdCaution : Ice);
		Ribbon(Type,316,149,254,TEXT("THRUST"),Tel.DriveLoad01,Teal);
		Ribbon(Type,316,212,254,TEXT("CORE"),Tel.CoreHeat01,Condition(1.f-Tel.CoreHeat01));
		Velocity(Type,Tel);
		const bool bReady=Tel.bPowerPlantOnline && Tel.bEnginesOnline;
		Section(P,34,454,TEXT("DISTRIBUTION"),
			FString::Printf(TEXT("%d / %d / %d"),Tel.PowerPips[0],Tel.PowerPips[1],Tel.PowerPips[2]));
		// Show all six available units even between presets. Each bus
		// has four positions. Keyboard changes appear here too.
		const TCHAR* BusLabel[]={TEXT("ENG"),TEXT("WEP"),TEXT("SHD")};
		const FLinearColor Pigment[]={Ice,Ink,Teal};
		for (int32 Bus=0; Bus<3; ++Bus)
		{
			const float X=49.f+Bus*155.f;
			P.Text(BusLabel[Bus],X,355,16,Ink,FP::Left,FP::Bold,76);
			P.Text(FString::Printf(TEXT("%d"),Tel.PowerPips[Bus]),X+111,348,24,MfdActive,FP::Right,FP::Bold);
			for (int32 Pip=0; Pip<4; ++Pip)
			{
				const float U=X+8+Pip*28;
				const auto& Dye=Pip<Tel.PowerPips[Bus] ? Pigment[Bus] : Track;
				const auto Low=MfdTint(Dye,.47f);
				P.Triangle({U-7,401},{U-1,385},{U+19,385},Low,Dye,Dye);
				P.Triangle({U-7,401},{U+19,385},{U+13,401},Low,Dye,Low);
			}
		}
		Section(P,526,465,TEXT("MAIN BUS"),bReady ? TEXT("ONLINE") : TEXT("P    RESTART"),bReady ? Teal : MfdCaution);
	}

	void Thermal(const FP& P,const FSpaceMfdTelemetry& Tel,bool bReady)
	{
		const FPrint Type(P,Tel);
		const auto& Pump=!bReady ? MfdOffline : Tel.bRapidCooling ? Teal : Ice;
		const auto& Skin=Tel.EntrySheath01>.14f ? MfdCaution : Condition(1.f-Tel.SkinThermal01);
		const auto Title=[&](float L,float R,const TCHAR* Caption,const FString& Value,const FLinearColor& Dye)
		{
			Type.Print(Caption,L,86,15.f,Ink,FP::Left,.24f);
			Type.Print(Value,R,83,18.f,Dye,FP::Right,.19f,212.f);
			P.Line(L,118,L+21,118,Dye,3.f);
			P.Line(L+23,118,L+29,112,Dye,2.f);
			P.Rect(L+34,111,R-L-34,2,Track);
		};
		Title(36,487,TEXT("AIRFLOW"),Tel.bAtmo ? FString::Printf(TEXT("MACH %.2f"),Tel.AirMach)
			: FString(TEXT("VACUUM")),Tel.bAtmo ? Core : Ink);
		Title(536,988,TEXT("THERMAL"),!bReady ? TEXT("PUMP OFF") : Tel.bRapidCooling ? TEXT("RAPID") : TEXT("AUTO"),
			bReady ? Pump : MfdCaution);

		// Flow stations overlay the same projected hull as STS. A pair
		// of diverging traces at each intake shows actual gate travel.
		constexpr float X=148.f,Y=238.f,Scale=7.7f;
		for (float Sign : {-1.f,1.f})
		{
			for (int I=0; I<4; ++I)
			{
				const float U=X+Sign*(39.f+I*15.f);
				P.Line(U,145,U,165,Track,1.4f);
				P.Line(U,165,U+Sign*18,192,Track,1.4f);
				P.Line(U+Sign*18,192,U+Sign*18,210+I*9,Track,1.4f);
			}
			const float Centre=X+Sign*3.9f*Scale;
			const float Travel=10.f*FMath::Clamp(Tel.Intake01,0.f,1.f);
			for (float Dir : {-1.f,1.f})
			{
				const float U=Centre+Dir*5.f;
				const float L=U+Dir*Travel;
				const auto& Stream=Tel.Intake01>.06f ? Ice : Dusk;
				P.Line(L,174,L,189,Stream,1.6f);
				P.Line(L,189,U,200,Stream,1.6f);
				P.Line(U,200,U,209,Stream,1.6f);
				P.Triangle({U-3,208},{U+3,208},{U,214},Stream);
			}
		}
		MfdPlan(P,Tel,X,Y,24.f*Scale,Tel.EntrySheath01>.14f ? MfdCaution : Core,EPlan::Thermal);
		Ribbon(Type,282,139,205,TEXT("INTAKE"),Tel.Intake01,Ice);
		Ribbon(Type,282,196,205,TEXT("RAD L"),Tel.Radiator01[0],Pump);
		Ribbon(Type,282,253,205,TEXT("RAD R"),Tel.Radiator01[1],Pump);
		Ribbon(Type,282,310,205,TEXT("COIL"),Tel.ExchangerHeat01,Tel.ExchangerHeat01>.25f ? MfdCaution : Ice);

		// The core and the remaining cooling margin are complementary
		// fractions of one range. Their arcs meet at the same pointer.
		const float Heat=FMath::Clamp(Tel.CoreHeat01,0.f,1.f);
		const auto Temp=Condition(1.f-Heat);
		constexpr float U=642.f,V=231.f,R=87.f,Start=-134.f,Sweep=268.f;
		const FRose Ring{U,V};
		const float At=Start+Sweep*Heat;
		P.Arc(U,V,R,Track,8.f,Start,Start+Sweep);
		if (Heat>.001f) { P.Arc(U,V,R,Temp,7.f,Start,At); }
		if (Tel.CoolerHeadroom01>.001f) { P.Arc(U,V,R-11,Pump,3.4f,At,Start+Sweep); }
		P.Arc(U,V,R+6,MfdCaution,2.f,Start+Sweep*.75f,Start+Sweep);
		for (int I=0; I<=32; ++I)
		{
			const float A=Start+Sweep*I/32.f;
			const bool bMajor=I%4==0;
			Ring.Notch(P,A,R+8,bMajor ? R+16 : R+11,bMajor ? Ink : Dusk,bMajor ? 2.3f : 1.7f);
			if (bMajor && I && I<32) { Ring.Notch(P,A,R-5,R+4,Deep,2.1f); }
		}
		Ring.Notch(P,At,R-15,R+11,MfdActive,3.1f);
		P.Triangle(Ring.At(At,R+6),Ring.At(At-3.4f,R+17),Ring.At(At+3.4f,R+17),MfdActive);
		Type.Print(TEXT("CORE"),U,183,13,Ink,FP::Centre,.23f);
		Type.Print(FString::Printf(TEXT("%.0f"),290.f+560.f*Heat),U,214,34,Heat>.75f ? MfdFault : MfdActive,FP::Centre,.14f);
		Type.Print(TEXT("K"),U,261,16,Temp,FP::Centre);
		Type.Print(TEXT("MARGIN"),U,303,12.f,Ink,FP::Centre);
		Type.Print(FString::Printf(TEXT("%.0f%%"),100.f*Tel.CoolerHeadroom01),U,328,19.f,Pump,FP::Centre);
		Ribbon(Type,782,139,206,TEXT("SKIN"),Tel.SkinThermal01,Skin);
		Ribbon(Type,782,224,206,TEXT("WEP"),Tel.GunHeat01,Condition(1.f-Tel.GunHeat01));
		Ribbon(Type,782,310,206,TEXT("BOOST"),Tel.BoostReserve01,Tel.BoostReserve01<.2f ? MfdCaution : Pump);

		P.Rect(36,374,451,1.8f,Track);
		P.Rect(536,374,452,1.8f,Track);
		Type.Print(FString::Printf(TEXT("%.0f M/S"),Tel.AirspeedMps),36,393,16,Ink,FP::Left,.17f,199);
		Type.Print(FString::Printf(TEXT("Q  %.1f KPA"),Tel.AirLoadKPa),487,393,16,Ink,FP::Right,.17f,223);
		Type.Print(FString::Printf(TEXT("BOOST LIM  %.0f%%"),Tel.BoostLimit01*100.f),536,393,16,Ink,FP::Left,.15f,201);
		Type.Print(FString::Printf(TEXT("REGEN  %.1f%%/S"),Tel.ReserveRateHz*100.f),988,393,16,Pump,FP::Right,.15f,219);
		const TCHAR* Tip=!bReady ? TEXT("ENGINE POWER REQUIRED FOR COOLING")
			: Tel.bRapidCooling ? TEXT("COAST TO RECHARGE FASTER   /   SELECT AUTO FOR FULL BOOST")
			: TEXT("RAPID COOLING LOWERS PEAK BOOST AND SHORTENS RECHARGE");
		Type.Legend(Tip,55,555,914,37,14,bReady ? Ink : MfdCaution,FP::Centre);
	}

	// Hold the channel and berth fixed while the clearance counts down
	// and the landing computer takes over. The small plan view is north
	// along the berth, identical in orientation to the approach cue.
	void Channel(const FP& P,const FSpaceMfdTelemetry& Tel,const FString& Status,bool bAssigned)
	{
		const FPrint Type(P,Tel);
		const auto& Signal=Tel.bBoarding ? MfdCaution : bAssigned || Tel.bOnGround ? Teal : Ice;
		Type.Print(TEXT("FLIGHT CONTROL"),36,89,13.f,Ink,FP::Left,.23f);
		P.Rect(36,116,615,1.9f,Track);
		P.Rect(36,116,27,2.5f,Signal);
		Type.Legend(Tel.CommsChannel.ToUpper(),36,130,624,35,24,MfdActive);
		const FString Pad=Tel.AssignedPad+TEXT("   /   ")+Tel.LandingStage;
		Type.Legend(Pad,36,171,624,27,16,Signal);
		Type.Legend(Status,36,297,624,31,15,MfdCaution);
		if (!Tel.bHasBerth)
		{
			if (Tel.bRadioContact)
			{
				Type.Legend(Tel.TargetName,36,229,624,31,17,Core);
				Type.Legend(FString::Printf(TEXT("%.2f KM"),Tel.TargetDistM*.001f),694,144,288,60,24,Ice,FP::Right);
				Type.Legend(FString::Printf(TEXT("%+.1f M/S"),Tel.ClosingMps),694,202,288,36,17,Ink,FP::Right);
			}
			return;
		}
		const auto Read=[&](float X,const TCHAR* Name,double Value,const TCHAR* Unit)
		{
			Type.Print(Name,X,221,13,Ink);
			Type.Print(FString::Printf(TEXT("%.1f %s"),Value,Unit),X,249,21,MfdActive,FP::Left,.14f,186);
		};
		Read(36,TEXT("HEIGHT"),FMath::Max(Tel.PadOffsetM.Z,0.),TEXT("M"));
		Read(258,TEXT("OFFSET"),Tel.PadOffsetM.Size2D(),TEXT("M"));
		Read(474,TEXT("SINK"),Tel.SinkMps,TEXT("M/S"));
		const FRose Ring{838,206};
		PadScope(P,{Ring.X,Ring.Y},100.f,Tel.PadSizeM,Tel.PadOffsetM,Tel.PadYawDeg,Signal);
		for (int I=0; I<48; ++I)
		{
			const bool bMajor=I%6==0;
			Ring.Notch(P,I*7.5f,106.f,bMajor ? 116.f : 109.f,bMajor ? Signal : Dusk,bMajor ? 2.8f : 1.7f);
		}
	}

	void Navigation(const FP& P,const FSpaceMfdTelemetry& Tel,bool bProfile)
	{
		const FPrint Type(P,Tel);
		const float End=bProfile ? 463.f : 986.f;
		Type.Print(TEXT("NAVIGATION"),36,94,14.f,Ink,FP::Left,.24f);
		Type.Print(Tel.bJumping ? TEXT("IN TRANSIT") : Tel.bCoupledFlight ? TEXT("ASSIST") : TEXT("DRIFT"),
			End,94,14.f,Tel.bJumping ? Teal : Core,FP::Right);
		P.Rect(36,121,End-36,1.9f,Track);
		P.Rect(36,121,26,2.5f,Ice);
		Type.Legend(Tel.RouteDestination.ToUpper(),36,132,End-36,41,26,MfdActive);
		const bool bKm=FMath::Abs(Tel.AltitudeM)>=9999.5f;
		const FString Height=bKm ? FString::Printf(TEXT("%.1f KM"),Tel.AltitudeM*.001f)
			: FString::Printf(TEXT("%.0f M"),Tel.AltitudeM);
		Type.Legend(FString::Printf(TEXT("%.0f M/S"),Tel.SpeedMps),36,181,194,30,17,Core);
		Type.Legend(Height,235,181,228,30,17,Tel.bTerrainCritical ? MfdFault : Core,FP::Right);
		Ribbon(Type,36,240,427,TEXT("JUMP FUEL"),Tel.JumpFuel01,Tel.JumpFuel01<.2f ? MfdCaution : Teal);
		Ribbon(Type,36,308,427,TEXT("DRIVE CHARGE"),Tel.JumpCharge01,Tel.JumpCharge01<.99f ? MfdCaution : Ice);
		// When there is no forward terrain trace the right window is
		// free for the local attitude and climb readout. It uses the
		// same plan, gear travel and retractable fins as the STS page.
		if (bProfile) { return; }
		const float X=827.f,Y=275.f;
		P.Arc(X,Y,95,Track,2.f,-75,75);
		P.Arc(X,Y,95,Track,2.f,105,255);
		for (int I=0; I<24; ++I)
		{
			const bool bMajor=I%3==0;
			FRose{X,Y}.Notch(P,I*15.f,98,bMajor ? 104 : 101,bMajor ? Ink : Dusk,1.75f);
		}
		MfdPlan(P,Tel,X,Y,141,Core);
		Type.Print(TEXT("V/S  M/S"),548,239,14,Ink);
		const float Rate=FMath::Abs(Tel.ClimbMps)<.05f ? 0.f : Tel.ClimbMps;
		Type.Print(FString::Printf(TEXT("%+.1f"),Rate),548,266,22,Core,FP::Left,.15f,154);
		Type.Print(Tel.bOnGround ? TEXT("LANDED") : Tel.bAtmo ? TEXT("ATMO") : TEXT("VACUUM"),548,325,14,Ink);
	}

	void Profile(const FPrint& Type,const FSpaceMfdTelemetry& Tel)
	{
		const FP& P=Type.P;
		constexpr float X=303.f,Y=173.f;
		constexpr float Axis[]={0.f,180.f,-90.f,90.f};
		const FRose Frame{X,Y};
		// Registration points on the survey grid are spaced 4 metres
		// apart. The broken arcs follow all four shield sectors.
		constexpr float Span=137.f;
		constexpr float Grid=Span/6.f;
		for (int32 Row=-3;Row<=3;++Row)
		{
			for (int32 Col=-3; Col<=3; ++Col)
			{
				if (Col*Col+Row*Row>13) { continue; }
				P.Rect(X+Grid*Col-1,Y+Grid*Row-1,2,2,Track);
			}
		}
		for (int32 I=0; I<4; ++I)
		{
			const float Centre=Axis[I];
			const float Power=Tel.bShieldsOnline ? FMath::Clamp(Tel.ShieldFaces[I],0.f,1.f) : 0.f;
			const auto Tone=Condition(Power);
			P.Arc(X,Y,93.f,Track,5.7f,Centre-39.f,Centre+39.f);
			if (Power>0.f) { P.Arc(X,Y,93.f,Tone,4.7f,Centre-39*Power,Centre+39*Power); }
			P.Arc(X,Y,85.f,Track,1.6f,Centre-34.f,Centre+34.f);
			for (int Tick=-4;Tick<=4;++Tick)
			{
				const float A=Centre+8.f*Tick;
				Frame.Notch(P,A,98.f,Tick%4==0 ? 103.f : 100.f,Tick%4==0 ? Ink : Dusk,Tick%4==0 ? 2.4f : 1.7f);
			}
			for (float Sign : {-1.f,1.f})
			{
				Frame.Notch(P,Centre+39.f*Sign,88.f,97.f,Power>.95f ? Core : Dusk,1.65f);
			}
		}
		MfdPlan(P,Tel,X,Y,Span,Tel.HullIntegrity01>.58f ? Core : Condition(Tel.HullIntegrity01));
		// Link both wake traces to nozzle load. The ramp, gear and
		// heat exchanger vanes move independently within this projection.
		if (Tel.bEnginesOnline && Tel.DriveLoad01>.025f)
		{
			for (float Sign : {-1.f,1.f})
			{
				const float U=X+Sign*23.1f;
				P.Triangle({U-4,Y+72},{U+4,Y+72},{U,Y+73+Tel.DriveLoad01*10.f},Core,Core,Dusk);
			}
		}
		const bool bKm=Tel.AltitudeM>=9999.5f;
		const auto& HeightTint=Tel.bTerrainCritical ? MfdFault : Core;
		Type.Print(bKm ? TEXT("ALT  KM") : TEXT("ALT  M"),34,94,14.f,Ink);
		const float Metres=FMath::Abs(Tel.AltitudeM)<.5f ? 0.f : Tel.AltitudeM;
		const FString Height=bKm ? FString::Printf(TEXT("%.1f"),Metres*.001f) : FString::Printf(TEXT("%.0f"),Metres);
		Type.Print(Height,34,119,27,HeightTint,FP::Left,.16f,148.f);
		P.Rect(34,161,133,1.7f,Track);
		P.Rect(34,161,9,1.7f,Tel.bTerrainCritical ? MfdFault : Dusk);
		const float Rate=FMath::Abs(Tel.ClimbMps)<.05f ? 0.f : Tel.ClimbMps;
		Type.Print(TEXT("V/S  M/S"),34,179,14.f,Ink);
		Type.Print(FString::Printf(TEXT("%+.1f"),Rate),34,203,20,MfdActive,FP::Left,.15f,134.f);
		if (FMath::Abs(Rate)>=.1f)
		{
			const float V=Rate>0.f ? 207.f : 218.f;
			const float To=Rate>0.f ? V+10.f : V-10.f;
			P.Triangle({181,V},{174,To},{188,To},HeightTint);
		}
		const auto* State=Tel.bOnGround ? TEXT("LANDED") : Tel.bJumping ? TEXT("TRANSIT")
			: Tel.bAtmo ? TEXT("ATMO") : TEXT("VACUUM");
		Type.Print(State,35,249,13.f,Ink,FP::Left,.26f);
	}

	void Status(const FP& P,const FSpaceMfdTelemetry& Tel,bool bGearMoving,bool bRampMoving,bool bRampHeld)
	{
		const FPrint Type(P,Tel);
		if (Tel.Landing.Live) { DrawLandingSurvey(P,Tel); }
		else { Profile(Type,Tel); }
		Ribbon(Type,472,86,232,TEXT("HULL"),Tel.HullIntegrity01,Condition(Tel.HullIntegrity01));
		Ribbon(Type,472,149,232,TEXT("FUEL"),Tel.JumpFuel01,Tel.JumpFuel01<.2f ? MfdCaution : Teal);
		if (Tel.bAtmo && Tel.AirMach>.095f)
		{
			Type.Print(TEXT("MACH"),472,219,14,Ink);
			Type.Print(FString::Printf(TEXT("%.2f"),Tel.AirMach),704,212,22,
				Tel.AirMach>.93f && Tel.AirMach<1.07f ? MfdCaution : MfdActive,FP::Right);
		}
		else
		{
			Type.Print(TEXT("ASSIST"),472,219,14,Ink);
			Type.Print(Tel.bCoupledFlight ? TEXT("ON") : TEXT("DRIFT"),704,216,17,
				Tel.bCoupledFlight ? Ice : MfdCaution,FP::Right);
		}
		const int32 Count=FMath::Min(Tel.BayHealth.Num(),6);
		for (int32 I=0; I<Count; ++I)
		{
			const auto& Bay=Tel.BayHealth[I];
			const float V=91.f+I*30.f;
			const auto Dye=Bay.Value<.59f ? Condition(Bay.Value) : Ink;
			MfdFitLabel(P,Bay.Key,762,V,86,22,16,Dye,FP::Left);
			P.Rect(858,V+9,81,4,Track);
			P.Rect(858,V+9,81*Bay.Value,4,Dye);
			P.Text(FString::Printf(TEXT("%.0f"),100.f*Bay.Value),991,V+1,16,Dye,FP::Right,FP::Mono);
		}
		const TCHAR* Flag=bRampHeld ? TEXT("RAMP HELD") : bRampMoving ? TEXT("RAMP MOVING") :
			Tel.bRampOpen ? TEXT("RAMP OPEN") : bGearMoving ? TEXT("GEAR MOVING") : TEXT("SEALED");
		Section(P,34,454,TEXT("AIRFRAME"),Flag,bRampMoving || Tel.bRampOpen || bGearMoving ? MfdCaution : Teal);
		Section(P,512,466,TEXT("EXTERIOR"),Tel.HullRegistry,Ink);
	}
}

