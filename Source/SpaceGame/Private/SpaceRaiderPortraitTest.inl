// Matched, repeatable views of the same ship before and after an art
// change. The lower pass flies from the ramp through a bank and stop.
// Cut to a separate, sun-oriented orbit for the four silhouette views.
void ASpaceGameMode::TickRaiderPortraitTest(const float DeltaSeconds)
{
	FRaiderAirRun& Run = *RaiderAirRun;
	auto* PC = GetWorld()->GetFirstPlayerController();
	if (!Planet || !Outpost || Outpost->Pads().IsEmpty() || Run.Timer>32.)
	{
		Run.Check(false,FString::Printf(TEXT("home berth and timely progress in portrait phase %d"),TestPhase));
		Run.Next(*Camera);
		return;
	}
	const ASpaceShip::FPad& Pad = Outpost->Pads()[0];
	const auto Next = [this,&Run]()
	{
		++TestPhase;
		TestNote = 0;
		Run.Timer = Run.NextSample = 0.;
		Run.Aim = FVector2D::ZeroVector;
	};
	if (TestPhase==0)
	{
		if (!StandingReady(DeltaSeconds,TEXT("raider-portrait"))) { return; }
		if (Ship->Class().Id!=TEXT("wyvern_v7")) { Ship->SetClass(TEXT("wyvern_v7")); }
		Ship->ParkOnPad(Planet,Pad);
		Ship->SnapParts(1.,1.);
		Ship->SetLightChannel(ASpaceShip::ELightChannel::Cabin,1);
		Ship->SeatPilot(Walker);
		Ship->SetThirdPersonCamera(false);
		Ship->Script=ASpaceShip::FCommands();
		Next();
		return;
	}
	const int32 PhaseNumber=TestPhase;
	const double T=Run.Timer;
	const FVector Up=Planet->UpAt(Ship->GetActorLocation());
	const FVector Above=Ship->GetActorQuat().UnrotateVector(Up);
	const double Roll=FMath::Atan2(-Above.Y,Above.Z);
	const double Pitch=FMath::Asin(FMath::Clamp(Above.X,-1.,1.));
	const double Height=(Ship->GetActorLocation()-Pad.CentreCm).Dot(Pad.Up)*.01;
	const bool bCockpit=PhaseNumber==2;
	if (AHUD* Overlay=PC->GetHUD()) { Overlay->bShowHUD=false; }
	AActor* Target=bCockpit ? static_cast<AActor*>(Ship) : static_cast<AActor*>(Camera);
	if (PC->GetViewTarget()!=Target) { PC->SetViewTarget(Target); }
	if (!bCockpit && Camera->GetAttachParentActor()!=Ship)
	{
		Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform);
	}

	// Hold each keyframe briefly so a slow capture does not alter framing.
	// The three final reference angles match the deck and entry passes.
	struct FLens { double At; FVector From, Aim; float Fov; const TCHAR* Photo; };
	static const FLens Walk[]={
		{1.66,{-14.77,-1.36,.37},{-7.15,-.08,1.08},56.f,TEXT("01_ramp")},
		{5.32,{-13.58,-6.88,.61},{-8.21,-4.19,1.21},54.f,TEXT("02_pod")},
		{10.3,{-9.19,-14.74,.87},{-4.43,-10.,.73},61.f,TEXT("03_tip")}
	};
	// Head angles in degrees. Use the actual pilot camera and head limits.
	static const FLens Helm[]={
		{1.51,{0.,0.,0.},{},0.f,TEXT("04_dashboard")},
		{3.89,{-24.,-23.,0.},{},0.f,TEXT("05_port")},
		{6.71,{31.,-27.,0.},{},0.f,TEXT("06_starboard")}
	};
	static const FLens Rising[]={
		{1.27,{-13.02,-10.76,-1.34},{-5.92,-3.26,.42},64.f,TEXT("07_lift")},
		{6.35,{-25.4,-9.3,5.54},{-1.1,-.51,.85},59.f,TEXT("08_climb")}
	};
	static const FLens Drive[]={
		{1.29,{-14.07,-4.98,2.2},{-8.92,-4.16,1.34},49.f,TEXT("09_engine")},
		{4.91,{-16.36,-10.98,5.87},{-6.17,-4.12,1.29},53.f,TEXT("10_fins")}
	};
	static const FLens Curve[]={
		{1.44,{-17.,-11.81,3.81},{-3.15,-6.83,1.26},60.f,TEXT("11_turn")},
		{4.13,{-8.42,-15.56,5.85},{-4.59,-9.38,.74},53.f,TEXT("12_wing")}
	};
	static const FLens Brake[]={
		{1.18,{8.76,-8.41,3.76},{1.31,-3.82,1.37},53.f,TEXT("13_fairing")},
		{4.87,{12.9,-2.31,2.15},{7.41,0.,1.26},30.f,TEXT("14_canopy")}
	};
	static const FLens Orbit[]={
		{2.61,{29.4,21.,9.2},{.85,.0,.7},52.f,TEXT("15_high")},
		{5.55,{12.29,30.15,4.33},{.32,.0,.89},54.f,TEXT("16_side")},
		{10.36,{-23.52,19.55,25.18},{-.2,.0,1.17},62.f,TEXT("17_plan")},
		{13.44,{-28.7,10.4,8.8},{1.2,0.,.7},58.f,TEXT("18_vacuum")}
	};
	// Optional macro pass. The first lens follows the left nacelle through
	// a yaw reversal. The close interior views cut between actual fittings.
	static const FLens Engines[]={
		{1.05,{-13.14,-6.22,2.68},{-9.88,-4.04,1.47},57.f,TEXT("19_idle")},
		{3.55,{-12.96,-4.78,1.83},{-10.32,-4.05,1.52},47.f,TEXT("20_slew")},
		{5.45,{-18.13,-0.08,2.56},{-8.43,0,1.53},76.f,TEXT("21_yaw")},
		{7.1,{-14.43,2.62,4.16},{-9.87,3.99,1.51},48.f,TEXT("22_differential")},
		{9.53,{-12.5,6.95,3.85},{-9.84,4.08,1.6},55.f,TEXT("23_boost")},
		{12.15,{-11.99,5.97,2.95},{-9.85,4.05,1.49},59.f,TEXT("24_brake")}
	};
	static const FLens Details[]={
		{2.1,{7.248,0,1.267},{7.62,0,1.135},52.f,TEXT("25_flow")},
		{4.92,{7.332,0.616,0.977},{7.658,1.262,1.019},56.f,TEXT("26_com")},
		{7.37,{7.387,-0.745,1.112},{7.684,-1.279,1.041},51.f,TEXT("27_postcard")},
		{9.88,{7.348,-0.574,1.203},{7.988,-0.886,1.326},48.f,TEXT("28_sill")},
		{12.43,{7.11,-0.13,1.299},{7.69,-0.373,1.013},66.f,TEXT("29_helm")},
		{14.8,{7.102,0.155,1.309},{7.667,0.367,0.999},69.f,TEXT("30_target")}
	};
	static const TConstArrayView<FLens> Tracks[]={Walk,Helm,Rising,Drive,Curve,Brake,Orbit,Engines,Details};
	const auto Track=Tracks[PhaseNumber-1];
	ASpaceShip::FCommands Input;
	const TCHAR* Photo=nullptr;
	if (TestNote<Track.Num() && T>=Track[TestNote].At && !FScreenshotRequest::IsScreenshotRequested())
	{
		Photo=Track[TestNote++].Photo;
		const FString File=FString(Photo)+TEXT(".png");
		Run.Images.Add(File);
		FScreenshotRequest::RequestScreenshot(Run.Directory/File,false,false);
	}
	const FLens& A=Track[FMath::Max(TestNote-1,0)];
	const FLens& B=Track[FMath::Min(TestNote,Track.Num()-1)];
	const double U=B.At<=A.At ? 0. : PhaseNumber==9 ? (T>B.At-.94 ? 1. : 0.)
		: FMath::SmoothStep(A.At+.29,B.At-.39,T);
	if (PhaseNumber==9)
	{
		// A cut precedes each photo by 940 ms, including when a slow
		// frame crosses the cue. Never invalidate temporal history twice.
		const int32 Current = FMath::Clamp(TestNote-(U==1. ? 0 : 1),0,Track.Num()-1);
		Run.bScriptedCut = Current!=Run.DetailShot;
		Run.DetailShot = Current;
	}
	const FVector From=FMath::Lerp(A.From,B.From,U);
	const FVector Aim=FMath::Lerp(A.Aim,B.Aim,U);
	const float Fov=FMath::Lerp(A.Fov,B.Fov,static_cast<float>(U));
	if (bCockpit)
	{
		const FVector2D Want(FMath::DegreesToRadians(From.X),FMath::DegreesToRadians(From.Y));
		Input.bLook=true;
		Input.Look=Want-Run.Aim;
		Run.Aim=Want;
	}
	else
	{
		Camera->SetActorRelativeLocation(From*100.);
		Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(Aim-From,FVector::UpVector).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
	}
	const auto* Aero = Ship->AeroEquipment();
	if (Run.bCheckAero && Aero)
	{
		const auto& Left = Aero->Drives().Jets[0];
		const auto& Right = Aero->Drives().Jets[1];
		Run.bVaneAligned &= Aero->Aligned();
		Run.MaxVane = FMath::Max(Run.MaxVane,FMath::Min(Left.Position,Right.Position));
		Run.MaxSpill = FMath::Max(Run.MaxSpill,static_cast<double>(Aero->Glow(0)));
		if (PhaseNumber==9 && !Run.bHeaterOn)
		{
			Run.PocketLumens = FMath::Max(Run.PocketLumens,FMath::Min(Aero->ReadingLight(0),Aero->ReadingLight(1)));
		}
		if (PhaseNumber==8)
		{
			Run.MaxPortBias = FMath::Max(Run.MaxPortBias,Left.Position-Right.Position);
			Run.MaxStarboardBias = FMath::Max(Run.MaxStarboardBias,Right.Position-Left.Position);
		}
	}
	if (Photo || T>=Run.NextSample)
	{
		auto Info=MakeShared<FJsonObject>();
		Info->SetNumberField(TEXT("phase"),PhaseNumber);
		Info->SetNumberField(TEXT("time_s"),T);
		Info->SetNumberField(TEXT("frame_ms"),1000.*DeltaSeconds);
		Info->SetNumberField(TEXT("height_m"),Height);
		Info->SetNumberField(TEXT("speed_mps"),Ship->SpeedMps());
		Info->SetNumberField(TEXT("bank_deg"),FMath::RadiansToDegrees(Roll));
		Info->SetNumberField(TEXT("gear"),Ship->GearState());
		Info->SetNumberField(TEXT("boost"),Ship->Handling().Boost);
		Info->SetNumberField(TEXT("density"),Ship->Handling().Density);
		Info->SetNumberField(TEXT("thrust"),Ship->Thrust());
		Info->SetNumberField(TEXT("axial"),Ship->Handling().AxialLoad);
		Info->SetNumberField(TEXT("cabin"),Ship->CabinLightMode());
		if (const auto* Glass = Ship->GlassEquipment()) { Info->SetBoolField(TEXT("defog"),Glass->Pane.Heater); }
		if (Aero)
		{
			const auto& Left = Aero->Drives().Jets[0];
			const auto& Right = Aero->Drives().Jets[1];
			Info->SetNumberField(TEXT("port_deg"),FMath::RadiansToDegrees(Left.Angle()));
			Info->SetNumberField(TEXT("starboard_deg"),FMath::RadiansToDegrees(Right.Angle()));
			Info->SetNumberField(TEXT("port_gap_cm"),200.*Left.GapM());
			Info->SetNumberField(TEXT("starboard_gap_cm"),200.*Right.GapM());
			Info->SetNumberField(TEXT("port_flow"),Left.Level);
			Info->SetNumberField(TEXT("starboard_flow"),Right.Level);
			Info->SetNumberField(TEXT("port_lumens"),Aero->Glow(0));
			Info->SetNumberField(TEXT("starboard_lumens"),Aero->Glow(1));
			Info->SetNumberField(TEXT("pocket_lumens"),Aero->ReadingLight(0));
			Info->SetNumberField(TEXT("vane_updates"),Aero->LinkageUpdates());
			Info->SetNumberField(TEXT("vane_mean_ms"),Aero->MeanMs());
			Info->SetNumberField(TEXT("vane_peak_ms"),Aero->PeakMs());
			Info->SetBoolField(TEXT("vane_aligned"),Aero->Aligned());
		}
		Info->SetNumberField(TEXT("fov"),bCockpit ? PC->PlayerCameraManager->GetFOVAngle() : Fov);
		Info->SetStringField(TEXT("camera"),From.ToString());
		Info->SetStringField(TEXT("target"),Aim.ToString());
		if (Photo) { Info->SetStringField(TEXT("image"),FString(Photo)+TEXT(".png")); }
		if (const auto* Coating=Ship->AirframeFinish())
		{
			Info->SetNumberField(TEXT("paint_water"),Coating->Surface().Water);
			Info->SetNumberField(TEXT("paint_dust"),Coating->Surface().Dust);
			Info->SetNumberField(TEXT("paint_snow"),Coating->Surface().Snow);
		}
		Run.Samples.Add(MakeShared<FJsonValueObject>(Info));
		Run.NextSample=T+.067;
	}
	const bool bDone=T>Track.Last().At+.47 && TestNote==Track.Num();
	if (PhaseNumber==1)
	{
		if (bDone)
		{
			Run.Check(Ship->HasPilot() && Ship->IsLanded() && Ship->IsRampOpen(),TEXT("on pad with ramp open"));
			Input.bRamp=true;
			Next();
		}
	}
	else if (PhaseNumber==2)
	{
		if (bDone && Ship->IsRampShut())
		{
			Run.Check(Ship->CockpitMfd(0) && Ship->CockpitMfd(1) && Ship->AttitudeEquipment(),
				TEXT("three instrument faces in pilot view"));
			Next();
		}
	}
	else if (PhaseNumber<=6)
	{
		const bool bLaunch=PhaseNumber==3;
		const bool bRoll=PhaseNumber==5;
		const bool bStop=PhaseNumber==6;
		const double Bank=bRoll ? .728 : 0.;
		Input.Up=bLaunch && Height<660. ? (T<2.26 ? 1. : .76) : 0.;
		Input.Forward=bLaunch ? (T>2.26 ? .82 : 0.) : bStop ? 0. : .83;
		Input.bBurn=bRoll && T>.33 && T<1.57;
		Input.bBrake=bStop;
		Input.PitchRad=((bStop ? 0. : bLaunch ? .155 : .041)-Pitch)*2.2*DeltaSeconds;
		Input.RollRad=(Bank-Roll)*2.21*DeltaSeconds;
		if (bLaunch && Height>48. && Ship->IsGearGoingDown()) { Input.bGear=true; }
		if (bRoll) { Run.BankDeg=FMath::Max(Run.BankDeg,FMath::Abs(FMath::RadiansToDegrees(Roll))); }
		Run.FastestLeaderMps=FMath::Max(Run.FastestLeaderMps,Ship->SpeedMps());
		if (bDone)
		{
			if (bLaunch) { Run.Check(!Ship->IsLanded() && Height>100.,TEXT("vertical launch clear of ramp")); }
			if (bRoll)
			{
				Run.Check(Run.BankDeg>30. && Run.FastestLeaderMps>110. && Ship->IsGearUp(),
					FString::Printf(TEXT("bank %.1f degrees, %.1f m/s, gear up"),Run.BankDeg,Run.FastestLeaderMps));
			}
			if (bStop)
			{
				Run.Check(Ship->SpeedMps()<3. && !Ship->IsLanded(),TEXT("airborne at rest after brake"));
				const FVector SolarAxis=PlanetUnreal::Direction(planet::normalized(SunPlace()));
				const FVector Light=FVector::VectorPlaneProject(SolarAxis,Up).GetSafeNormal(UE_SMALL_NUMBER,Ship->GetActorRightVector());
				const FVector Ahead=(Light.Cross(Up)+Light*.35).GetSafeNormal();
				const double AboveM=Planet->Terrain().radiusM()+Planet->Visual().Atmo.AtmoHeightKm*1000.+6200.;
				Ship->PlaceInFlight(Planet,Planet->GetActorLocation()+Up*(AboveM*100.),Ahead,Up);
				Ship->SnapParts(0.,0.);
				Input={};
			}
			Next();
		}
	}
	else if (PhaseNumber==7 && bDone)
	{
		Run.Check(!Ship->IsLanded() && Ship->Handling().Density<.00001,TEXT("cold vacuum for reference views"));
		if (Run.bCheckAero)
		{
			const bool bOriginal = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernAero"));
			Run.Check(bOriginal ? !Aero : Aero && Aero->Dash() && Aero->Cursor(0) && Aero->Cursor(1) && Aero->Aligned(),
				TEXT("requested drive, wing, and cockpit assembly installed"));
			Next();
		}
		else { Run.Next(*Camera); }
	}
	else if (PhaseNumber==8)
	{
		Input.Forward = T<1.58 || T>10.13 ? 0. : T<7.81 ? .537 : 1.;
		Input.YawRad = (T<3.8 || T>7.93 ? 0. : T<5.79 ? .492 : -.492)*DeltaSeconds;
		Input.bBurn = T>8.37 && T<9.87;
		Input.bBrake = T>10.13;
		if (bDone)
		{
			if (Aero)
			{
				Run.Check(Run.MaxVane>.81 && Aero->Drives().Jets[0].Position<.37,
					FString::Printf(TEXT("opened to %.1f%% and closed under braking"),100.*Run.MaxVane));
				Run.Check(Run.MaxPortBias>.089 && Run.MaxStarboardBias>.089,FString::Printf(
					TEXT("linked travel in opposite turns %.1f%% and %.1f%%"),100.*Run.MaxPortBias,100.*Run.MaxStarboardBias));
				Run.Check(FSpaceWyvernWorkLight::Gain()==0.f || Run.MaxSpill>10800.*FSpaceWyvernWorkLight::Gain(),
					TEXT("light inside both exhausts follows pressure"));
			}
			Next();
		}
	}
	else if (PhaseNumber==9)
	{
		// A split-power indication in the macro view, followed by a tour
		// of the side panels. Use the crew's own heater command on STS.
		Input.Forward = T<2.53 ? .42 : 0.;
		Input.YawRad = (T>.25 && T<2.68 ? .397 : 0.)*DeltaSeconds;
		Input.bBrake = T>2.87;
		if (T>10.32 && !Run.bHeaterOn)
		{
			Run.bHeaterOn = true;
			Ship->SetLightChannel(ASpaceShip::ELightChannel::Cabin,2);
			if (const auto* Pane = Ship->GlassEquipment())
			{
				auto* Panel = Ship->CockpitMfd(1);
				FString Button;
				const bool bTap = Panel && Panel->ClickAtUV(FVector2D(.61,.875),&Button);
				Run.Check(bTap && Button==TEXT("mfd_sts_glass") && Pane->Pane.Heater,TEXT("canopy heat through STS"));
			}
		}
		if (bDone)
		{
			if (Aero)
			{
				Run.Check(FSpaceWyvernWorkLight::Gain()==0.f || (Run.PocketLumens>0.f && Aero->ReadingLight(0)>0.f
					&& Aero->ReadingLight(0)<.65f*Run.PocketLumens && Aero->ReadingLight(1)<.65f*Run.PocketLumens),
					TEXT("map and radio lights follow red cabin mode"));
				Run.Check(Run.bVaneAligned && Aero->LinkageUpdates()>42,FString::Printf(
					TEXT("vane and needle travel matched for %d updates, mean %.4f ms peak %.4f ms"),
					Aero->LinkageUpdates(),Aero->MeanMs(),Aero->PeakMs()));
				if (const auto* Paint=Ship->AirframeFinish())
				{
					Run.Check(Paint->InSync() && Paint->ExteriorSlots()>34 && Paint->CockpitSlots()>11,
						TEXT("foil, shutter and dash finish receives ship conditions"));
				}
			}
			Run.Next(*Camera);
		}
	}
	Ship->Script=Input;
}
