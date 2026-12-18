// Enter Arden from above the top of its actual atmosphere. The initial
// position is the only staged transform. The full trajectory uses normal
// throttle, roll, pitch, brake and camera inputs in the production solver.
void ASpaceGameMode::TickRaiderEntryTest(const float DeltaSeconds)
{
	FRaiderAirRun& Run=*RaiderAirRun;
	auto* PC=GetWorld()->GetFirstPlayerController();
	const auto Next=[this,&Run]()
	{
		++TestPhase;
		Run.Timer=0.;
		TestNote=0;
	};
	if (TestPhase==0)
	{
		if (!StandingReady(DeltaSeconds,TEXT("raider-entry"))) { return; }
		if (Ship->Class().Id != TEXT("wyvern_v7") && SpaceShips::Has(TEXT("wyvern_v7"))) { Ship->SetClass(TEXT("wyvern_v7")); }
		const double Ceiling=Planet->Visual().Atmo.AtmoHeightKm*1000.;
		Run.Vertical=Planet->UpAt(Ship->GetActorLocation());
		const FVector Light=FVector::VectorPlaneProject(PlanetUnreal::Direction(planet::normalized(SunPlace())),Run.Vertical)
			.GetSafeNormal(UE_SMALL_NUMBER,Ship->GetActorRightVector());
		Run.Ahead=(Light.Cross(Run.Vertical)+Light*.35).GetSafeNormal();
		Run.FieldCm=Planet->GetActorLocation()+Run.Vertical*(Planet->Terrain().radiusM()*100.);
		Ship->PlaceInFlight(Planet,Run.FieldCm+Run.Vertical*((Ceiling+6200.)*100.),Run.Ahead,Run.Vertical);
		Ship->SnapParts(0.,0.);
		Ship->SeatPilot(Walker);
		Ship->SetThirdPersonCamera(false);
		Ship->Script=ASpaceShip::FCommands();
		PC->SetViewTarget(Camera);
		Next();
		return;
	}
	const auto* Sheet=Ship->EntryEquipment();
	auto* Mfd=Ship->CockpitMfd(0);
	if (!Sheet || !Mfd || !Ship->HasPilot() || Run.Timer>29.)
	{
		Run.Check(false,FString::Printf(TEXT("entry rig %d, panel %d, pilot %d, phase %d within time"),Sheet!=nullptr,
			Mfd!=nullptr,Ship->HasPilot(),TestPhase));
		Run.Next(*Camera);
		return;
	}
	const double Top=Planet->Visual().Atmo.AtmoHeightKm*1000.;
	const double Alt=(Ship->GetActorLocation()-Planet->GetActorLocation()).Size()*.01-Planet->Terrain().radiusM();
	const double H=Alt/FMath::Max(1.,Top);
	const auto& Heat=Ship->LeadingEdge();
	const FVector Up=Planet->UpAt(Ship->GetActorLocation());
	const FVector LocalUp=Ship->GetActorQuat().UnrotateVector(Up);
	const double Pitch=FMath::Asin(FMath::Clamp(LocalUp.X,-1.,1.));
	const double Roll=FMath::Atan2(-LocalUp.Y,LocalUp.Z);
	const int32 PhaseNumber=TestPhase;
	const double T=Run.Timer;
	const auto View=[PC](AActor* Actor, bool bHud)
	{
		if (PC->GetViewTarget()!=Actor) { PC->SetViewTarget(Actor); }
		if (AHUD* Overlay=PC->GetHUD()) { Overlay->bShowHUD=bHud; }
	};
	const auto Outside=[this,&View](const FVector& From, const FVector& To,float Fov)
	{
		if (Camera->GetAttachParentActor()!=Ship) { Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform); }
		Camera->SetActorRelativeLocation(From*100.);
		Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(To-From,FVector::UpVector).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		View(Camera,false);
	};
	const TCHAR* Picture=nullptr;
	const auto Shot=[&Run,&Picture](const TCHAR* Name)
	{
		const FString Key=FString(Name)+TEXT(".png");
		if (Picture || Run.Images.Contains(Key) || FScreenshotRequest::IsScreenshotRequested()) { return; }
		Picture=Name;
		Run.Images.Add(Key);
		FScreenshotRequest::RequestScreenshot(Run.Directory/Key,false,false);
	};
	ASpaceShip::FCommands Input;
	double WantPitch=0.;
	double WantRoll=0.;
	Run.EntryTime+=DeltaSeconds;
	Run.PeakSheath=FMath::Max(Run.PeakSheath,Heat.Sheath);
	Run.PeakPressureKPa=FMath::Max(Run.PeakPressureKPa,Heat.PressureKPa);
	Run.PeakSkin=FMath::Max(Run.PeakSkin,Heat.Skin);
	Run.PeakBuffet=FMath::Max(Run.PeakBuffet,Heat.Buffet);
	if (Sheet->Showing())
	{
		++Run.TraceFrames;
		Run.TraceMs+=Sheet->SubmitMs();
		Run.PeakTraceMs=FMath::Max(Run.PeakTraceMs,Sheet->SubmitMs());
	}
	switch (PhaseNumber)
	{
	case 1:
		Outside({29.4,21.,9.2},{.85,.0,.7},52.f);
		if (T>1.37 && !TestNote)
		{
			FString DisplayAction;
			const bool bClicked=Mfd->ClickAtUV(FVector2D(.44,.052),&DisplayAction);
			Run.Check(bClicked && DisplayAction==TEXT("mfd_tab_3"),FString::Printf(TEXT("HEAT page via left MFD, %s"),*DisplayAction));
			TestNote=1;
		}
		if (T>2.08) { Shot(TEXT("01_high")); }
		if (T>2.63)
		{
			Run.Check(H>1. && Heat.Density==0. && !Heat.Visible() && !Sheet->Showing(),TEXT("cold vacuum above atmosphere"));
			Next();
		}
		break;
	case 2:
		Input.Forward=1.;
		WantPitch=-.357;
		if (H>.972)
		{
			Outside({-28.7,10.4,8.8},{1.2,0.,.7},58.f);
			if (T>2.46 && H>1.) { Shot(TEXT("02_vacuum")); }
		}
		else
		{
			Outside({22.7,22.6,5.8},{.9,.0,.7},58.f);
			if (Heat.Sheath>.145 || H<.852) { Shot(TEXT("03_limb")); }
		}
		if (H<.822)
		{
			Run.Check(Run.Images.Contains(TEXT("02_vacuum.png")) && Heat.AirspeedMps>2570. && Heat.Density>.001,
				FString::Printf(TEXT("crossed boundary under throttle at %.0f m/s"),Heat.AirspeedMps));
			Next();
		}
		break;
	case 3:
		Input.Forward=1.;
		WantPitch=-.323;
		WantRoll=.44;
		if (H>.732)
		{
			Outside({14.2,31.6,3.8},{.57,0.,1.1},58.f);
			if (H<.784) { Shot(TEXT("04_shock")); }
		}
		else
		{
			Outside({19.27,6.86,3.41},{9.26,.04,.88},59.f);
			if (H<.689) { Shot(TEXT("05_nose")); }
		}
		if (H<.635) { Next(); }
		break;
	case 4:
		Input.Forward=1.;
		WantPitch=FMath::Clamp((.522*Top-Alt)*.000071,-.244,.131);
		WantRoll=T<2.13 ? .36 : -.451;
		if (T<3.67)
		{
			View(Ship,true);
			if (T>.85) { Shot(TEXT("06_cockpit")); }
			if (T>1.62)
			{
				const FVector Point=Mfd->GetRelativeTransform().TransformPosition(FVector(0.,-4.,2.2));
				const FRotator AimDeg=(Point-Ship->CockpitEyeLocalM()*100.).Rotation();
				const FVector2D Want(FMath::DegreesToRadians(AimDeg.Yaw),FMath::DegreesToRadians(AimDeg.Pitch));
				Input.bLook=true;
				Input.Look=Want-Run.Aim;
				Run.Aim=Want;
			}
			if (T>2.68) { Shot(TEXT("07_heat")); }
		}
		else if (T<5.64)
		{
			Outside({-23.17,12.55,13.05},{1.08,.0,.73},61.f);
			if (T>4.61) { Shot(TEXT("08_pass")); }
		}
		else
		{
			Outside({29.2,17.7,7.9},{.93,0.,.72},51.f);
			if (T>6.53) { Shot(TEXT("09_peak")); }
		}
		if (T>7.26)
		{
			Run.Check(Sheet->Showing() && Sheet->Vertices()>500 && Sheet->LampLumens()>50.f,
				FString::Printf(TEXT("leading edge %d vertices and %.0f lumen cockpit bounce"),Sheet->Vertices(),Sheet->LampLumens()));
			Run.Check(Run.PeakSheath>.59 && Run.PeakSkin>.34 && Run.PeakBuffet>.17 && Run.PeakPressureKPa>370.,
				FString::Printf(TEXT("peak sheath %.3f skin %.3f buffet %.3f q %.1f kPa"),
					Run.PeakSheath,Run.PeakSkin,Run.PeakBuffet,Run.PeakPressureKPa));
			Next();
		}
		break;
	case 5:
		Input.bBrake=true;
		Outside({29.2,17.7,7.9},{.93,0.,.72},51.f);
		if (T>1.12 && Heat.Sheath<.057) { Shot(TEXT("10_afterglow")); }
		if (T>2.54)
		{
			Run.Check(Heat.Sheath<.02 && Heat.Skin>.08 && Sheet->Showing(),TEXT("pressure wave dissipated before ceramic heat"));
			Next();
		}
		break;
	case 6:
		Input.bBrake=true;
		if (T<4.23)
		{
			View(Ship,true);
			if (T>1.58) { Shot(TEXT("11_cooling")); }
		}
		else
		{
			Outside({29.2,17.7,7.9},{.93,0.,.72},51.f);
			if (T>5.24 && !Sheet->Showing()) { Shot(TEXT("12_clear")); }
		}
		if (Run.Images.Contains(TEXT("12_clear.png")) && !Picture)
		{
			Run.Check(!Sheet->Showing() && Sheet->LampLumens()==0.f && Heat.Skin<.046 && Ship->SpeedMps()<7.,
				TEXT("clear hull and quiet hover"));
			Run.Check(Run.TraceFrames>30,FString::Printf(TEXT("entry CPU %.4f ms/frame, peak %.3f ms in %d hot frames"),
				Run.TraceMs/FMath::Max(1,Run.TraceFrames),Run.PeakTraceMs,Run.TraceFrames));
			Run.Next(*Camera);
		}
		break;
	}
	Input.PitchRad=(WantPitch-Pitch)*2.47*DeltaSeconds;
	Input.RollRad=(WantRoll-Roll)*2.16*DeltaSeconds;
	Ship->Script=Input;
	auto Sample=MakeShared<FJsonObject>();
	Sample->SetNumberField(TEXT("phase"),PhaseNumber);
	Sample->SetNumberField(TEXT("time_s"),Run.EntryTime);
	Sample->SetNumberField(TEXT("frame_ms"),DeltaSeconds*1000.);
	Sample->SetNumberField(TEXT("cpu_ms"),Sheet->SubmitMs());
	Sample->SetNumberField(TEXT("height_m"),Alt);
	Sample->SetNumberField(TEXT("top_m"),Top);
	Sample->SetNumberField(TEXT("density"),Heat.Density);
	Sample->SetNumberField(TEXT("speed_mps"),Ship->SpeedMps());
	Sample->SetNumberField(TEXT("airspeed_mps"),Heat.AirspeedMps);
	Sample->SetNumberField(TEXT("climb_mps"),Up.Dot(Ship->Velocity())*.01);
	Sample->SetNumberField(TEXT("pitch_deg"),FMath::RadiansToDegrees(Pitch));
	Sample->SetNumberField(TEXT("bank_deg"),FMath::RadiansToDegrees(Roll));
	Sample->SetNumberField(TEXT("pressure_kpa"),Heat.PressureKPa);
	Sample->SetNumberField(TEXT("flux"),Heat.Flux);
	Sample->SetNumberField(TEXT("sheath"),Heat.Sheath);
	Sample->SetNumberField(TEXT("skin"),Heat.Skin);
	Sample->SetNumberField(TEXT("buffet"),Heat.Buffet);
	Sample->SetNumberField(TEXT("bow_lm"),Sheet->LampLumens());
	Sample->SetBoolField(TEXT("draw"),Sheet->Showing());
	if (Picture)
	{
		Sample->SetStringField(TEXT("image"),Picture);
		UE_LOG(LogRaiderAir,Display,TEXT("[raider-air] %s h %.1fkm, %.0f m/s, rho %.4f, q %.1f kPa, sheath %.3f, skin %.3f"),
			Picture,Alt*.001,Heat.AirspeedMps,Heat.Density,Heat.PressureKPa,Heat.Sheath,Heat.Skin);
	}
	Run.Samples.Add(MakeShared<FJsonValueObject>(Sample));
}
