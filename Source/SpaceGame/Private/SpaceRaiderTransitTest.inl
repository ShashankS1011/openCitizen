// Valehaven round trip. The only placement is the initial parking operation.
// Use the real helm, MFD clearances and return computer for the rest of the
// route. No travel mode, position corrections, time scaling or forced gear.
void ASpaceGameMode::TickRaiderTransitTest(const float DeltaSeconds)
{
	FRaiderAirRun& Run = *RaiderAirRun;
	auto* PC = GetWorld()->GetFirstPlayerController();
	if (!Planet || !Outpost || Outpost->Pads().IsEmpty())
	{
		Run.Check(false, TEXT("planet and home berth available through flight"));
		Run.Next(*Camera);
		return;
	}
	const ASpaceShip::FPad& Pad = Outpost->Pads()[0];
	const auto Next = [this, &Run]()
	{
		++TestPhase;
		TestNote = 0;
		Run.Timer = Run.NextSample = 0.;
		Run.Aim = FVector2D::ZeroVector;
	};
	if (TestPhase == 0)
	{
		if (!StandingReady(DeltaSeconds, TEXT("raider-transit"))) { return; }
		if (Ship->Class().Id != TEXT("wyvern_v7") && SpaceShips::Has(TEXT("wyvern_v7")))
		{
			Ship->SetClass(TEXT("wyvern_v7"));
		}
		Ship->ParkOnPad(Planet, Pad);
		Ship->SnapParts(1., 1.);
		Ship->SeatPilot(Walker);
		Ship->SetThirdPersonCamera(false);
		Ship->Script = ASpaceShip::FCommands();
		PC->SetViewTarget(Ship);
		Next();
		return;
	}

	auto* Port = Ship->CockpitMfd(0);
	auto* Starboard = Ship->CockpitMfd(1);
	const auto* Glass = Ship->GlassEquipment();
	const auto* Edge = Ship->EntryEquipment();
	if (!Port || !Starboard || !Ship->HasPilot() || !Glass || !Edge || Run.Timer > 49.)
	{
		Run.Check(false, FString::Printf(TEXT("both panels %d, pilot %d, glass %d, hull %d, phase %d within time"),
			Port && Starboard, Ship->HasPilot(), Glass != nullptr, Edge != nullptr, TestPhase));
		Run.Next(*Camera);
		return;
	}

	const auto View = [PC](AActor* Actor, bool bHud)
	{
		if (PC->GetViewTarget() != Actor) { PC->SetViewTarget(Actor); }
		if (AHUD* Overlay = PC->GetHUD()) { Overlay->bShowHUD = bHud; }
	};
	const auto Outside = [this, &View](const FVector& From, const FVector& To, float Fov)
	{
		if (Camera->GetAttachParentActor() != Ship)
		{
			Camera->AttachToActor(Ship, FAttachmentTransformRules::KeepWorldTransform);
		}
		Camera->SetActorRelativeLocation(From * 100.);
		Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(To - From, FVector::UpVector).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		View(Camera, false);
	};
	const auto Click = [&Run](USpaceDiegeticScreenComponent* Mfd, double U, double V, const TCHAR* Expected)
	{
		FString Result;
		const bool bHit = Mfd->ClickAtUV(FVector2D(U, V), &Result);
		Run.Check(bHit && Result == Expected, FString::Printf(TEXT("sent %s, received %s"), Expected, *Result));
	};
	const TCHAR* Picture = nullptr;
	const auto Shot = [&Run, &Picture](const TCHAR* Name)
	{
		const FString Key = FString(Name) + TEXT(".png");
		if (Picture || Run.Images.Contains(Key) || FScreenshotRequest::IsScreenshotRequested()) { return; }
		Picture = Name;
		Run.Images.Add(Key);
		FScreenshotRequest::RequestScreenshot(Run.Directory / Key, false, false);
	};

	const double T = Run.Timer;
	const int32 PhaseNumber = TestPhase;
	const auto& Heat = Ship->LeadingEdge();
	const auto* Dial = Ship->AttitudeEquipment();
	if (Dial)
	{
		using Signal = spaceflight::instrument::Signal;
		Run.WorstGlobeDeg = FMath::Max(Run.WorstGlobeDeg,Dial->GlobeErrorDeg());
		Run.WorstBallCm = FMath::Max(Run.WorstBallCm,Dial->BallErrorCm());
		Run.bHeatWindow |= Dial->Strip().Heat == Signal::Amber;
		Run.bGreenGear |= Dial->Strip().Gear == Signal::Green;
		Run.bMovingGear |= Dial->Strip().Gear == Signal::Amber;
		Run.bDarkGear |= Dial->Strip().Gear == Signal::Standby;
	}
	const auto Read = Ship->ReadPad(Pad);
	const FVector Here = (Ship->GetActorLocation() - Planet->GetActorLocation()) * .01;
	const FVector Berth = (Pad.CentreCm - Planet->GetActorLocation()) * .01;
	const FVector Speed = Ship->Velocity() * .01;
	const FVector Vertical = Here.GetSafeNormal();
	const double Top = Planet->Visual().Atmo.AtmoHeightKm * 1000.;
	const double H = Here.Size() - Berth.Size();
	const double V = Speed.Dot(Vertical);
	const double Bank = FMath::Atan2(-Vertical.Dot(Ship->GetActorRightVector()), Vertical.Dot(Ship->GetActorUpVector()));
	const double Pitch = FMath::Asin(FMath::Clamp(Vertical.Dot(Ship->GetActorForwardVector()), -1., 1.));
	ASpaceShip::FCommands Input;
	const auto LookAt = [this, &Input, &Run](const USpaceDiegeticScreenComponent* Mfd)
	{
		const FVector Point = Mfd->GetRelativeTransform().TransformPosition(FVector(0., -3., 2.2));
		const FRotator AimDeg = (Point - Ship->CockpitEyeLocalM() * 100.).Rotation();
		const FVector2D Want(FMath::DegreesToRadians(AimDeg.Yaw), FMath::DegreesToRadians(AimDeg.Pitch));
		Input.bLook = true;
		Input.Look = Want - Run.Aim;
		Run.Aim = Want;
	};
	auto& Trip = Run.Trip;
	using spaceflight::arrival::Advice;
	const auto* Route = Ship->SurfaceRoute();
	const auto* Cue = Route && Route->Live() ? &Route->Chart.Guidance : nullptr;
	if (Cue)
	{
		++Run.GuidanceFrames;
		Run.ReturnMs += Route->ElapsedMs;
		Run.PeakReturnMs = FMath::Max(Run.PeakReturnMs,Route->ElapsedMs);
	}
	if (Run.bCheckReturn && PhaseNumber>=6 && PhaseNumber<=11 && !Cue)
	{
		Run.Check(false,TEXT("manual return stayed active from reversal to tower handoff"));
		Run.Next(*Camera);
		return;
	}
	Run.EntryTime += DeltaSeconds;
	double StepErrorM = 0.;
	if (PhaseNumber >= 2 && PhaseNumber <= 10)
	{
		const auto Axis = [](const FVector& A) { return planet::Vec3d(A.X, A.Y, A.Z); };
		spaceflight::transit::Sample S;
		S.HereM = Axis(Here);
		S.BerthM = Axis(Berth);
		S.BerthNose = Axis(Pad.Nose);
		S.Nose = Axis(Ship->GetActorForwardVector());
		S.Right = Axis(Ship->GetActorRightVector());
		S.Roof = Axis(Ship->GetActorUpVector());
		S.VelocityMps = Axis(Speed);
		S.GapM = Ship->LandingGapM();
		S.LimitMps = Ship->TopSpeedMps();
		S.TopM = Top;
		const auto Commands = Trip.Drive(DeltaSeconds, S, Cue, Run.bCheckReturn);
		Input.Forward = Commands.Stick.x;
		Input.Right = Commands.Stick.y;
		Input.Up = Commands.Stick.z;
		Input.bBrake = Commands.Brake;
		Input.RollRad = -Commands.Rates.x * DeltaSeconds;
		Input.PitchRad = -Commands.Rates.y * DeltaSeconds;
		Input.YawRad = Commands.Rates.z * DeltaSeconds;

		if (Heat.Density == 0. && H > Top) { Run.VacuumSec += spaceflight::MotionSeconds(DeltaSeconds); }
		if (PhaseNumber <= 5) { Run.DepartSheath = FMath::Max(Run.DepartSheath, Heat.Sheath); }
		if (PhaseNumber >= 7) { Run.HomeSheath = FMath::Max(Run.HomeSheath, Heat.Sheath); }
		if (PhaseNumber == 6) { Run.BankDeg = FMath::Max(Run.BankDeg, FMath::Abs(FMath::RadiansToDegrees(Bank))); }
		if (Run.PreviousDt > 0.)
		{
			// Tick order may be either side of the ship. Account for both
			// legitimate simulation intervals when testing for discontinuity.
			const FVector Mean = (Run.PrevVelocity + Speed) * .5;
			const FVector Change = Here - Run.PrevHere;
			StepErrorM = FMath::Min((Change - Mean * Run.PreviousDt).Size(),
				(Change - Mean * spaceflight::MotionSeconds(DeltaSeconds)).Size());
			Run.WorstStep = FMath::Max(Run.WorstStep, StepErrorM);
		}
		Run.PrevHere = Here;
		Run.PrevVelocity = Speed;
		Run.PreviousDt = spaceflight::MotionSeconds(DeltaSeconds);
	}
	switch (PhaseNumber)
	{
	case 1:
		if (T <= 4.7)
		{
			View(Ship, true);
			if (T > 1.4 && !Ship->IsSeatTransitioning())
			{
				LookAt(Starboard);
				if (TestNote == 0)
				{
					Click(Starboard, .80, .053, TEXT("mfd_tab_6"));
					++TestNote;
				}
				else if (T > 2. && TestNote == 1)
				{
					Click(Starboard, .75, .64, TEXT("mfd_com_takeoff"));
					++TestNote;
				}
				if (T > 3.2) { Shot(TEXT("01_tower")); }
			}
		}
		else if (T < 10.)
		{
			Outside({-17., 6., 2.}, {-4.6, 0., .35}, 58.f);
			if (TestNote == 2)
			{
				Click(Port, .44, .052, TEXT("mfd_tab_3"));
				++TestNote;
			}
			if (T > 8.3) { Shot(TEXT("02_seal")); }
		}
		else { View(Ship, true); }
		if (T > 11.3)
		{
			Run.Check(Ship->DepartureSeconds() > 0. && Ship->IsLanded() && Ship->IsRampShut(),
				TEXT("prepared and sealed before launch"));
			Next();
		}
		break;
	case 2:
		View(Ship, true);
		if (H > 61.) { Shot(TEXT("03_liftoff")); }
		break;
	case 3:
		if (H < 630.)
		{
			Outside({24.8, -17., 7.3}, {.8, 0., .7}, 56.f);
			if (H > 367.) { Shot(TEXT("04_valehaven")); }
		}
		else if (H < 6120.)
		{
			View(Ship, true);
			if (H > 2210.) { Shot(TEXT("05_ascent")); }
		}
		else
		{
			Outside({13.5, 29.6, 6.1}, {.8, 0., .7}, 57.f);
			if (H > 8790.) { Shot(TEXT("06_cloudbreak")); }
		}
		break;
	case 4:
		View(Ship, true);
		if (H > .816 * Top) { Shot(TEXT("07_departure")); }
		break;
	case 5:
		if (T < 3.47)
		{
			View(Ship, true);
			if (Run.bCheckReturn && T<2.16)
			{
				// Use the moving eye and the physical touch surface at
				// orbital speed. A fallback UV click preserves later checks.
				const bool bTab = T<.92;
				const double U = bTab ? .92 : .75;
				const double VCoord = bTab ? .053 : .885;
				const auto SizeCm = Port->PhysicalSizeCm();
				const FVector Local = Port->GetRelativeTransform().TransformPosition(FVector(0.,(.5-U)*SizeCm.X,(.5-VCoord)*SizeCm.Y));
				const FRotator AimDeg = (Local - Ship->CockpitViewLocal().GetLocation()).Rotation();
				const FVector2D Want(FMath::DegreesToRadians(AimDeg.Yaw),FMath::DegreesToRadians(AimDeg.Pitch));
				Input.bLook = true;
				Input.Look = Want-Run.Aim;
				Run.Aim = Want;
				if ((T>.59 && TestNote==0) || (T>1.84 && TestNote==1))
				{
					const TCHAR* Expected = TestNote==0 ? TEXT("mfd_tab_7") : TEXT("mfd_nav_return");
					const bool bHover = Ship->FocusedCockpitMfd()==0 && Port->HoveredButtonId()==Expected;
					Run.Check(bHover,FString::Printf(TEXT("selected %s by ray, hover %s"),Expected,*Port->HoveredButtonId()));
					Input.bPanelClick = bHover;
					if (!bHover) { Click(Port,U,VCoord,Expected); }
					++TestNote;
				}
				if (T>1.54) { Shot(TEXT("08_nav")); }
			}
			else
			{
				LookAt(Port);
				if (T>(Run.bCheckReturn ? 2.93 : 1.92)) { Shot(TEXT("08_instruments")); }
			}
		}
		else
		{
			Outside({26.4, -19., 8.9}, {.8, 0., .7}, 55.f);
			if (T > 4.86) { Shot(TEXT("09_vacuum")); }
		}
		break;
	case 6:
		if (T < 2.97)
		{
			View(Ship, true);
			if (T > 1.01) { Shot(TEXT("10_bank")); }
			if (T > 1.38)
			{
				Input.bLook = true;
				const FVector2D Want(.0, -.408);
				Input.Look = Want - Run.Aim;
				Run.Aim = Want;
				if (T > 2.42) { Shot(TEXT("10b_gyro")); }
			}
		}
		else
		{
			Outside({-23.47, -13.2, 12.4}, {.4, 0., .7}, 59.f);
			if (T > 4.13) { Shot(TEXT("11_reversal")); }
		}
		break;
	case 7:
		View(Ship, true);
		if (Run.bCheckReturn && T<1.93)
		{
			LookAt(Port);
			if (T>1.45) { Shot(TEXT("12b_glide")); }
		}
		if (T > 2.47) { Shot(TEXT("12_return")); }
		break;
	case 8:
		if (H > .53 * Top)
		{
			Outside({24.3, 19.9, 10.6}, {.8, 0., .7}, 54.f);
			if (H < .697 * Top) { Shot(TEXT("13_compression")); }
		}
		else
		{
			View(Ship, true);
			if (H < .381 * Top) { Shot(TEXT("14_incandescent")); }
		}
		break;
	case 9:
		if (H > 1250.)
		{
			Outside({-21.5, 13.6, 8.9}, {.8, 0., .7}, 64.f);
			if (H < 2410.) { Shot(TEXT("15_valley")); }
		}
		else
		{
			View(Ship, true);
			if (H < 881.) { Shot(TEXT("16_final")); }
			if (Cue && Cue->Mode==Advice::Brake) { Shot(TEXT("16b_brake")); }
			if (Cue && Cue->Mode==Advice::GoAround && Route->Computer.MissedForSec>1.34) { Shot(TEXT("16c_escape")); }
		}
		break;
	case 10:
		// Look down the approach from behind the tail. Keep the berth
		// visible below the returning ship as it closes the last 40 m.
		if (Run.bCheckReturn && T<2.14)
		{
			View(Ship,true);
			LookAt(Port);
			if (T>1.44) { Shot(TEXT("17b_offset")); }
		}
		else
		{
			Outside({-18., 10., 38.}, {.38, -.4, -2.25}, 72.f);
			if (Trip.Distance < 43.) { Shot(TEXT("17_station")); }
		}
		break;
	case 11:
		View(Ship, true);
		if (Run.bCheckReturn && T<.74)
		{
			if (T>.38) { Shot(TEXT("17c_handoff")); }
			break;
		}
		LookAt(Starboard);
		if (TestNote == 0 && T > 1.18)
		{
			Run.Check(!Ship->IsLanded() && !Ship->IsAutoLanding() && Read.OffsetM() < 10. && FMath::Abs(H - Trip.HoverM) < 8.,
				FString::Printf(TEXT("manual return within %.2f m, height %.1f m"), Read.OffsetM(), H));
			if (Run.bCheckReturn)
			{
				Run.Check(Trip.MissedTurn && Trip.LowestPassM>55.,FString::Printf(TEXT("manual go-around, minimum %.1f m"),Trip.LowestPassM));
				Run.Check(Trip.Held && Cue && Cue->Radio && Cue->Mode==Advice::CallTower,TEXT("reacquired hover, COM in range"));
				const double Mean = Run.ReturnMs/FMath::Max(1,Run.GuidanceFrames);
				Run.Check(Run.GuidanceFrames>100 && Mean<.7,FString::Printf(TEXT("%d guidance frames, %.3f ms mean, %.3f ms peak"),
					Run.GuidanceFrames,Mean,Run.PeakReturnMs));
			}
			Click(Starboard, .25, .64, TEXT("mfd_com_land"));
			++TestNote;
		}
		if (T > 2.28) { Shot(TEXT("18_request")); }
		if (T > 3.16)
		{
			Run.Check(Ship->HoldsPad(Pad.CentreCm) && !Ship->IsAutoLanding(), TEXT("reserved same berth before handing over"));
			if (Run.bCheckReturn) { Run.Check(Cue && Cue->Cleared && Cue->Mode==Advice::Slot,TEXT("director confirms held pad")); }
			Click(Starboard, .25, .64, TEXT("mfd_com_land"));
			Next();
		}
		break;
	case 12:
		Run.HighestStrokeM = FMath::Max(Run.HighestStrokeM, Ship->GearStrokeM());
		if (T > 1.5 && TestNote == 0)
		{
			Run.Check(Ship->IsAutoLanding(), TEXT("second press engages approach"));
			if (Run.bCheckReturn) { Run.Check(!Cue,TEXT("automatic approach releases manual display")); }
			++TestNote;
		}
		if (Read.PositionM.z > 23.)
		{
			Outside({-13., 18., 37.}, {.81, -.32, -7.}, 70.f);
			if (T > 2.4) { Shot(TEXT("19_recovery")); }
		}
		else
		{
			Outside({19.5, -18.1, -.49}, {1.55, 0., .6}, 64.f);
			if (Read.PositionM.z < 12. && !Ship->IsLanded()) { Shot(TEXT("20_gear")); }
		}
		if (Ship->IsLanded() && !Ship->IsAutoLanding())
		{
			Run.LowestM = FMath::Min(Run.LowestM, T);
			if (T > Run.LowestM + .8) { Shot(TEXT("21_settled")); }
		}
		if (T > Run.LowestM + 1.42 || T > 41.)
		{
			Run.Check(Ship->IsLanded() && Ship->IsGearDown() && !Ship->HoldsPad(Pad.CentreCm), TEXT("touchdown on gear, slot released"));
			Run.Check(Read.OffsetM() < 1.5 && FMath::Abs(Read.PositionM.z) < .35,
				FString::Printf(TEXT("centre error %.2f m, height error %.2f m"), Read.OffsetM(), Read.PositionM.z));
			Run.Check(Run.HighestStrokeM > .006,
				FString::Printf(TEXT("struts compressed %.2f cm"), Run.HighestStrokeM * 100.));
			Run.Check(Ship->IsRampGoingOpen() || Ship->SetRamp(true),TEXT("ramp has clearance to open"));
			Run.ClickedSec=-1.;
			Next();
		}
		break;
	case 13:
		View(Ship, true);
		if (T > .2 && T < 2.33)
		{
			Input.bLook = true;
			const FVector2D Want(-1.447,-.268);
			Input.Look = Want - Run.Aim;
			Run.Aim = Want;
			if (T > 1.61) { Shot(TEXT("21b_registry")); }
		}
		else if (T >= 2.33) { LookAt(Starboard); }
		if (Ship->IsRampOpen() && Run.ClickedSec<0.) { Run.ClickedSec=T; }
		if (Run.ClickedSec>=0. && T>Run.ClickedSec+.45) { Shot(TEXT("22_home")); }
		if ((Run.ClickedSec>=0. && T>Run.ClickedSec+1.) || T>14.)
		{
			Run.Check(Ship->IsRampOpen() && Ship->IsLanded() && Ship->HasPilot(),
				FString::Printf(TEXT("ramp open after pilot returns, lock at %.2f s, travel %.3f"),Run.ClickedSec,Ship->RampState()));
			Run.Check(Run.WorstStep < 24., FString::Printf(TEXT("continuous flight, largest position residual %.2f m"), Run.WorstStep));
			Run.Check(Heat.Skin < .048 && Heat.Density > .31 && Heat.PressureKPa<.001,
				FString::Printf(TEXT("cool and back in atmosphere, skin %.3f, density %.4f, dynamic %.3f kPa"),
					Heat.Skin, Heat.Density, Heat.PressureKPa));
			if (!FParse::Param(FCommandLine::Get(),TEXT("NoWyvernAttitude")))
			{
				Run.Check(Dial && Run.WorstGlobeDeg < .042 && Run.WorstBallCm < .02,
					FString::Printf(TEXT("instrument tracking error %.4f deg and %.4f cm"),Run.WorstGlobeDeg,Run.WorstBallCm));
				Run.Check(Run.bGreenGear && Run.bMovingGear && Run.bDarkGear && Run.bHeatWindow,
					TEXT("gear status through full stroke, hot leading edge annunciated"));
			}
			Run.Next(*Camera);
		}
		break;
	}

	if (PhaseNumber >= 2 && PhaseNumber <= 10 && static_cast<int32>(Trip.Now) + 2 != PhaseNumber)
	{
		if (PhaseNumber == 2)
		{
			Run.Check(!Ship->IsLanded() && Ship->IsRampShut() && H > 140., TEXT("positive rate, bay sealed"));
		}
		if (PhaseNumber == 4)
		{
			Run.Check(Trip.PeakSpeed > 2600. && Ship->IsGearUp() && H > Top,
				FString::Printf(TEXT("left atmosphere under power at %.0f m/s"), Speed.Size()));
		}
		if (PhaseNumber == 5)
		{
			if (Run.bCheckReturn)
			{
				Run.Check(Route && Route->bLiftoff && Cue && Cue->Port && FVector::Dist(Route->FeetM,Berth)<.05,
					TEXT("same surface lift point offered in orbit"));
			}
			Run.Check(Trip.Summit > Top + 5100. && Trip.MaxDistance > 61000. && Heat.Density == 0.,
				FString::Printf(TEXT("vacuum at %.2f km, range %.2f km"), Trip.Summit * .001, Trip.MaxDistance * .001));
		}
		if (PhaseNumber == 6)
		{
			Run.Check(Run.BankDeg > 37. && FMath::Abs(Trip.HeadingError) < .05 && Run.VacuumSec > 9.,
				FString::Printf(TEXT("reversed course with %.1f deg bank in %.1f s of vacuum"), Run.BankDeg, Run.VacuumSec));
		}
		if (PhaseNumber == 8)
		{
			if (Run.bCheckReturn) { Run.Check(Trip.OnPath,TEXT("captured the displayed glide on rollout")); }
			Run.Check(Heat.Density > .02 && Run.HomeSheath > .11,
				FString::Printf(TEXT("pressure returned, departure sheath %.2f, arrival sheath %.2f"), Run.DepartSheath, Run.HomeSheath));
		}
		Next();
	}
	Ship->Script = Input;
	if (Picture || T >= Run.NextSample || TestPhase != PhaseNumber)
	{
		auto Data = MakeShared<FJsonObject>();
		Data->SetNumberField(TEXT("phase"), PhaseNumber);
		Data->SetNumberField(TEXT("time_s"), Run.EntryTime);
		Data->SetNumberField(TEXT("elapsed_s"), T);
		Data->SetNumberField(TEXT("frame_ms"), DeltaSeconds * 1000.);
		Data->SetNumberField(TEXT("height_m"), H);
		Data->SetNumberField(TEXT("top_m"), Top);
		Data->SetNumberField(TEXT("range_m"), Berth.Size() *
			FMath::Atan2(Here.Cross(Berth).Size(), Here.Dot(Berth)));
		Data->SetNumberField(TEXT("agl_m"), Ship->LandingGapM());
		Data->SetNumberField(TEXT("speed_mps"), Speed.Size());
		Data->SetNumberField(TEXT("limit_mps"), Ship->TopSpeedMps());
		Data->SetNumberField(TEXT("climb_mps"), V);
		Data->SetNumberField(TEXT("pitch_deg"), FMath::RadiansToDegrees(Pitch));
		Data->SetNumberField(TEXT("bank_deg"), FMath::RadiansToDegrees(Bank));
		Data->SetNumberField(TEXT("step_error_m"), StepErrorM);
		Data->SetNumberField(TEXT("vacuum_s"), Run.VacuumSec);
		Data->SetNumberField(TEXT("density"), Heat.Density);
		Data->SetNumberField(TEXT("pressure_kpa"), Heat.PressureKPa);
		Data->SetNumberField(TEXT("sheath"), Heat.Sheath);
		Data->SetNumberField(TEXT("skin"), Heat.Skin);
		Data->SetNumberField(TEXT("wet"), Glass->Pane.Water);
		Data->SetNumberField(TEXT("ice"), Glass->Pane.Rime);
		Data->SetNumberField(TEXT("gear"), Ship->GearState());
		Data->SetNumberField(TEXT("ramp"), Ship->RampState());
		Data->SetNumberField(TEXT("stroke_cm"), Ship->GearStrokeM() * 100.);
		Data->SetStringField(TEXT("stage"), Ship->ApproachStage());
		Data->SetBoolField(TEXT("inside"), PC->GetViewTarget() == Ship);
		if (Cue)
		{
			Data->SetStringField(TEXT("return"),Route->Chart.Instruction());
			Data->SetStringField(TEXT("return_to"),Route->Chart.Destination);
			Data->SetNumberField(TEXT("aim_deg"),FMath::RadiansToDegrees(Cue->PitchRad));
			Data->SetNumberField(TEXT("turn_deg"),FMath::RadiansToDegrees(Cue->HeadingRad));
			Data->SetNumberField(TEXT("aim_mps"),Cue->TargetMps);
			Data->SetNumberField(TEXT("aim_m"),Cue->PathM);
			Data->SetNumberField(TEXT("stop_m"),Cue->StopM);
			Data->SetNumberField(TEXT("brake_s"),Cue->SecondsToBrake);
			Data->SetNumberField(TEXT("guidance_ms"),Route->ElapsedMs);
			Data->SetBoolField(TEXT("brake_valid"),Cue->CanStop);
			Data->SetBoolField(TEXT("miss"),Trip.Late);
		}
		if (Dial)
		{
			Data->SetNumberField(TEXT("display_lm"),Dial->BeamLumens());
			Data->SetNumberField(TEXT("gyro_bank_deg"),FMath::RadiansToDegrees(Dial->Reading().BankRad));
			Data->SetNumberField(TEXT("gyro_pitch_deg"),FMath::RadiansToDegrees(Dial->Reading().PitchRad));
			Data->SetNumberField(TEXT("drift"),Dial->Reading().Drift);
			Data->SetNumberField(TEXT("window_gear"),static_cast<int32>(Dial->Strip().Gear));
			Data->SetNumberField(TEXT("window_heat"),static_cast<int32>(Dial->Strip().Heat));
		}
		if (Picture)
		{
			Data->SetStringField(TEXT("image"), Picture);
			UE_LOG(LogRaiderAir, Display, TEXT("[raider-air] %s t %.1fs h %.1fm range %.1fm, %.0f m/s, rho %.4f, sheath %.3f"),
				Picture, Run.EntryTime, H, Trip.Distance, Speed.Size(), Heat.Density, Heat.Sheath);
		}
		Run.Samples.Add(MakeShared<FJsonValueObject>(Data));
		Run.NextSample = TestPhase == PhaseNumber ? T + .115 : 0.;
	}
}
