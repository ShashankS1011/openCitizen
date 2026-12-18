		// -RaiderAirTest -CheckYaw. One placement in the Arden foothills,
		// then W, speed hold and four mouse turns. No pitch, heave, trim
		// or scripted attitude corrections during the run.
		if (TestPhase==0)
		{
			if (!StandingReady(DeltaSeconds,TEXT("raider-yaw"))) { return; }
			if (!Planet || !SpaceShips::Has(TEXT("wyvern_v7")))
			{
				Run.Check(false,TEXT("Arden and Wyvern available"));
				Run.Next(*Camera);
				return;
			}
			if (Ship->Class().Id!=TEXT("wyvern_v7")) { Ship->SetClass(TEXT("wyvern_v7")); }
			const auto Valley=planet::kArdenValley;
			const auto East=planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Valley));
			const auto North=planet::cross(Valley,East);
			const double Radius=Planet->Terrain().radiusM();
			const auto Hill=planet::normalized(Valley*Radius+North*3250.+East*1250.);
			const auto Bearing=FMath::DegreesToRadians(-8.);
			Run.Vertical=PlanetUnreal::Direction(Hill);
			Run.Ahead=PlanetUnreal::Direction(North*FMath::Cos(Bearing)+East*FMath::Sin(Bearing));
			Run.Ahead=FVector::VectorPlaneProject(Run.Ahead,Run.Vertical).GetSafeNormal();
			Run.Across=Run.Vertical.Cross(Run.Ahead);
			Run.FieldCm=Planet->FromPlanetM(Hill*(Radius+1095.))-Planet->GetActorLocation();
			Ship->PlaceInFlight(Planet,Planet->GetActorLocation()+Run.FieldCm,Run.Ahead,Run.Vertical);
			Ship->SeatPilot(Walker);
			Ship->SetThirdPersonCamera(false);
			Ship->Script=ASpaceShip::FCommands();
			Walker->SetShip(Ship);
			Run.Check(Ship->HasWyvernRefit() && Ship->HasMovingControls(),TEXT("Wyvern cockpit and exterior installed"));
			Run.Timer=0.;
			TestNote=0;
			TestPhase=1;
			return;
		}

		const int32 Leg=TestPhase;
		const double T=Run.Timer;
		if (!Ship->HasPilot() || Ship->IsLanded() || !Planet || T>8.)
		{
			Run.Check(false,FString::Printf(TEXT("airborne with pilot for turn phase %d at %.2f"),Leg,T));
			Run.Next(*Camera);
			return;
		}
		const FVector Position=Ship->GetActorLocation();
		const FVector Radial=Position-Planet->GetActorLocation();
		const FVector Up=Planet->UpAt(Position);
		const FVector LocalUp=Ship->GetActorQuat().UnrotateVector(Up);
		const FVector Forward=Ship->GetActorForwardVector();
		const FVector Level=FVector::VectorPlaneProject(Forward,Up).GetSafeNormal();
		const FVector Across=Up.Cross(Level);
		const FVector Velocity=Ship->Velocity()*.01;
		const auto& Handling=Ship->Handling();
		const double Speed=Velocity.Size();
		const double Height=Radial.Size()*.01-Planet->Terrain().radiusM();
		const double Gap=Planet->HeightAboveGroundM(Position);
		const double Bank=FMath::RadiansToDegrees(FMath::Atan2(-LocalUp.Y,LocalUp.Z));
		const double Pitch=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(LocalUp.X,-1.,1.)));
		const double Side=Leg==2 || Leg==5 ? 1. : -1.;
		const bool bPilotView=Leg==2 || Leg==4;
		const bool bThumb=Leg>=4;
		const bool bYaw=Leg>1 && T>=.70 && T<2.62;
		auto& Turn=Run.Turn;
		if (TestNote==0)
		{
			TestNote=1;
			Turn={};
			Turn.Course=Level;
			Turn.StartPitchDeg=Pitch;
			Turn.StartHeightM=Height;
		}
		const auto Azimuth=[&Up,&Turn](const FVector& Direction)
		{
			return FMath::RadiansToDegrees(FMath::Atan2(Up.Dot(Turn.Course.Cross(Direction)),Turn.Course.Dot(Direction)));
		};
		const double Heading=Azimuth(Level);
		const double Track=Azimuth(FVector::VectorPlaneProject(Velocity,Up));

		ASpaceShip::FCommands Fly;
		if (Leg==1)
		{
			if (T>.68 && TestNote==1)
			{
				if (Speed<245. && T<3.25) { Fly.Forward=1.; }
				else
				{
					Fly.bToggleHold=true;
					TestNote=2;
				}
			}
		}
		else
		{
			Fly.bPilotMouse=true;
			Fly.bStickThumb=bThumb && bYaw;
			if (bYaw)
			{
				// A held mouse stick gets just one 209-count sweep. Direct
				// steering receives a steady drag with the same rate demand.
				if (!bThumb) { Fly.YawRad=Side*.85*DeltaSeconds; }
				else if (Turn.StartSec<0.) { Fly.YawRad=Side*spaceflight::MouseStick::TravelRad; }
				if (Turn.StartSec<0.) { Turn.StartSec=T; }
			}
			if (Turn.StartSec>=0. && !bYaw && Turn.ReleasedSec<0.) { Turn.ReleasedSec=T; }
			if (Side*Bank>25. && Turn.LeanSec<0.) { Turn.LeanSec=T-Turn.StartSec; }
			if (Turn.ReleasedSec>=0. && FMath::Abs(Bank)<1. && Turn.LevelSec<0.)
			{
				Turn.LevelSec=T-Turn.ReleasedSec;
			}
			Turn.bLeaning |= Handling.AutoBank && Side*Bank>24.;
			Turn.bMouse |= Ship->Steering().Active && Side*Ship->Steering().X>.98;
		}
		Ship->Script=Fly;
		Turn.PeakBankDeg=FMath::Max(Turn.PeakBankDeg,Side*Bank);
		Turn.PeakPitchDeg=FMath::Max(Turn.PeakPitchDeg,FMath::Abs(Pitch-Turn.StartPitchDeg));
		Turn.PeakRiseM=FMath::Max(Turn.PeakRiseM,FMath::Abs(Height-Turn.StartHeightM));
		Turn.MinSpeedMps=FMath::Min(Turn.MinSpeedMps,Speed);
		Turn.MinGapM=FMath::Min(Turn.MinGapM,Gap);
		// Alternate the real pilot eye and a horizon-stable tracking lens.
		// In the cockpit, first include the flight path and then leave only
		// the physical horizon globe, MFDs and the view over the nose.
		if (AHUD* Overlay=PC->GetHUD()) { Overlay->bShowHUD=Leg==2; }
		if (bPilotView)
		{
			if (PC->GetViewTarget()!=Ship)
			{
				Camera->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
				PC->SetViewTarget(Ship);
			}
		}
		else
		{
			if (Camera->GetAttachParentActor()!=Ship)
			{
				Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform);
			}
			const double Sweep=FMath::SmoothStep(0.,Leg==1 ? 4.2 : 5.7,T);
			const double Angle=FMath::DegreesToRadians(Leg==1 ? 139.-32.*Sweep : Leg==3 ? -7.-22.*Sweep : 48.-49.*Sweep);
			// Leave the low wing and wingtip jet in frame at full bank.
			// Keep the same lens while the ship rolls level.
			const double Reach=Leg==1 ? 33. : Leg==3 ? 37.5 : 39.8;
			const double High=Leg==1 ? 6.9-1.9*Sweep : Leg==3 ? 6.4+2.2*Sweep : 12.2-6.4*Sweep;
			const FVector From=Position+(-Level*(Reach*FMath::Cos(Angle))+Across*(Reach*FMath::Sin(Angle))+Up*High)*100.;
			const FVector To=Position+(Level*(Leg==1 ? .65 : -1.)+Up*(Leg==1 ? 1.58 : .14))*100.;
			Camera->SetActorLocationAndRotation(From,FRotationMatrix::MakeFromXZ(To-From,Up).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(Leg==1 ? 57.f : 62.f);
			if (PC->GetViewTarget()!=Camera) { PC->SetViewTarget(Camera); }
		}
		FString Picture;
		const auto Shot=[&Run,&Picture,T](double At,const TCHAR* Name)
		{
			if (T<At || !Picture.IsEmpty() || FScreenshotRequest::IsScreenshotRequested()) { return; }
			const FString File=FString(Name)+TEXT(".png");
			if (Run.Images.Contains(File)) { return; }
			Picture=File;
			Run.Images.Add(File);
			FScreenshotRequest::RequestScreenshot(Run.Directory/File,false,false);
		};
		switch (Leg)
		{
		case 1: Shot(3.42,TEXT("01_valley")); break;
		case 2:
			Shot(.44,TEXT("02_forward"));
			Shot(2.26,TEXT("03_right"));
			Shot(4.88,TEXT("04_right_clear"));
			break;
		case 3:
			Shot(2.31,TEXT("05_left_aft"));
			Shot(3.62,TEXT("06_wings_level"));
			break;
		case 4:
			Shot(2.23,TEXT("07_left"));
			Shot(4.85,TEXT("08_left_clear"));
			break;
		case 5:
			Shot(2.34,TEXT("09_starboard"));
			Shot(5.13,TEXT("10_foothills"));
			break;
		default: break;
		}
		const auto Record=MakeShared<FJsonObject>();
		Record->SetNumberField(TEXT("phase"),Leg);
		Record->SetNumberField(TEXT("time_s"),T);
		Record->SetNumberField(TEXT("frame_ms"),DeltaSeconds*1000.);
		Record->SetNumberField(TEXT("speed_mps"),Speed);
		Record->SetNumberField(TEXT("hold_mps"),Handling.HoldMps);
		Record->SetNumberField(TEXT("wind_mps"),planet::length(Handling.WindMps));
		Record->SetNumberField(TEXT("height_m"),Height);
		Record->SetNumberField(TEXT("clearance_m"),Gap);
		Record->SetNumberField(TEXT("climb_mps"),Velocity.Dot(Up));
		Record->SetNumberField(TEXT("heading_change_deg"),Heading);
		Record->SetNumberField(TEXT("track_change_deg"),Track);
		Record->SetNumberField(TEXT("pitch_deg"),Pitch);
		Record->SetNumberField(TEXT("bank_deg"),Bank);
		Record->SetNumberField(TEXT("slip_deg"),FMath::RadiansToDegrees(Handling.SlipRad));
		Record->SetNumberField(TEXT("density"),Handling.Density);
		Record->SetNumberField(TEXT("wing"),Handling.Wing);
		Record->SetNumberField(TEXT("mouse_rad"),Fly.YawRad);
		Record->SetNumberField(TEXT("stick"),Ship->Steering().X);
		Record->SetBoolField(TEXT("auto_bank"),Handling.AutoBank);
		Record->SetBoolField(TEXT("thumb"),Fly.bStickThumb);
		Record->SetBoolField(TEXT("cockpit"),bPilotView);
		if (!Picture.IsEmpty()) { Record->SetStringField(TEXT("image"),Picture); }
		Run.Samples.Add(MakeShared<FJsonValueObject>(Record));
		if (T>=(Leg==1 ? 4.2 : 5.7))
		{
			if (Leg==1)
			{
				Run.Check(!Ship->IsDecoupled() && Ship->IsRampShut() && Ship->IsGearUp() &&
					Handling.Density>.65 && Handling.Wing>.9 && Speed>176. && Handling.HoldMps>180.,
					FString::Printf(TEXT("level approach %.1f m/s, speed hold %.1f m/s, air %.3f"),Speed,Handling.HoldMps,Handling.Density));
			}
			else
			{
				Run.Check(Turn.bLeaning && Turn.PeakBankDeg>=32. && Turn.PeakBankDeg<45. &&
					Side*Heading>35. && Side*Heading<92. && Side*Track>32.,
					FString::Printf(TEXT("leg %d bank %.2f, heading %+.2f, track %+.2f degrees"),Leg,Turn.PeakBankDeg,Heading,Track));
				Run.Check(Turn.PeakPitchDeg<.65 && Turn.PeakRiseM<24. && Turn.MinGapM>230. && Turn.MinSpeedMps>165.,
					FString::Printf(TEXT("leg %d pitch change %.3f deg, height change %.2f m, clearance %.0f m, speed %.0f m/s"),
						Leg,Turn.PeakPitchDeg,Turn.PeakRiseM,Turn.MinGapM,Turn.MinSpeedMps));
				Run.Check(Turn.bMouse==bThumb && !Ship->Steering().Active && FMath::Abs(Bank)<.4 &&
					Turn.LeanSec>0. && Turn.LeanSec<1. && Turn.LevelSec>.12 && Turn.LevelSec<2.,
					FString::Printf(TEXT("leg %d %s input, 25 deg in %.3f s, level after %.3f s"),
						Leg,bThumb ? TEXT("held") : TEXT("direct"),Turn.LeanSec,Turn.LevelSec));
			}
			if (Leg==5) { Run.Next(*Camera); }
			else
			{
				TestNote=0;
				++TestPhase;
				Run.Timer=0.;
			}
		}
