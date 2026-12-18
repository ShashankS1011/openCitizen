		// -RaiderPortraitTest -CheckDrive. A short atmospheric flight, two
		// measured orbital burns selected through the HEAT touch screen,
		// then a hot pad reset and a pilot's external walkaround in orbit.
		// Pose resets never reset the thermal circuit.
		auto& D = Run.Drive;
		const auto Advance = [&]()
		{
			++TestPhase;
			TestNote = 0;
			Run.Timer = Run.NextSample = 0.;
			Run.Aim = FVector2D::ZeroVector;
			D.Sequence = 0;
		};
		if (TestPhase==0)
		{
			if (!StandingReady(DeltaSeconds,TEXT("raider-drive"))) { return; }
			if (!Planet || !Outpost || Outpost->Pads().IsEmpty() || !SpaceShips::Has(TEXT("wyvern_v7")))
			{
				Run.Check(false,TEXT("Arden test range and Wyvern available"));
				Run.Next(*Camera);
				return;
			}
			D.bNoRig = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernInduction"));
			D.bNoVeil = D.bNoRig || FParse::Param(FCommandLine::Get(),TEXT("NoWyvernVeil"));
			D.bNoFlame = FParse::Param(FCommandLine::Get(),TEXT("NoWyvernExhaust"));
			if (Ship->Class().Id!=TEXT("wyvern_v7")) { Ship->SetClass(TEXT("wyvern_v7")); }
			const auto Valley = planet::kArdenValley;
			const auto East = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Valley));
			const auto North = planet::cross(Valley,East);
			const double Radius = Planet->Terrain().radiusM();
			const auto Foot = planet::normalized(Valley*Radius+North*3250.+East*1250.);
			Run.Vertical = PlanetUnreal::Direction(Foot);
			const FVector Light = FVector::VectorPlaneProject(PlanetUnreal::Direction(planet::normalized(SunPlace())),Run.Vertical)
				.GetSafeNormal(UE_SMALL_NUMBER,PlanetUnreal::Direction(East));
			Run.Ahead = (Light.Cross(Run.Vertical)+.35*Light).GetSafeNormal();
			Run.Across = Run.Vertical.Cross(Run.Ahead);
			Run.FieldCm = Planet->FromPlanetM(Foot*(Radius+1995.))-Planet->GetActorLocation();
			Ship->PlaceInFlight(Planet,Planet->GetActorLocation()+Run.FieldCm,Run.Ahead,Run.Vertical);
			Ship->SeatPilot(Walker);
			Ship->SetLightChannel(ASpaceShip::ELightChannel::Cabin,1);
			Ship->SetThirdPersonCamera(false);
			Ship->Script = ASpaceShip::FCommands();
			Walker->SetShip(Ship);
			Advance();
			return;
		}

		const int32 Leg = TestPhase;
		const double T = Run.Timer;
		auto* HeatPage = Ship->CockpitMfd(0);
		const auto* Wind = Ship->AeroEquipment();
		const auto* LiftRig = Ship->LiftEquipment();
		if (!Planet || !Outpost || Outpost->Pads().IsEmpty() || !Ship->HasPilot() || !Wind || !LiftRig || !HeatPage || T>15.)
		{
			Run.Check(false,FString::Printf(TEXT("pilot, instruments and actuator set available at step %d, %.2fs"),Leg,T));
			Run.Next(*Camera);
			return;
		}

		const auto& Air = Ship->LeadingEdge();
		const auto& Circuit = Ship->CoolingLoop();
		const auto& Motion = Ship->Handling();
		const double Speed = Ship->SpeedMps();
		const double Limit = FMath::Max(1.,Ship->TopSpeedMps());
		const double Mach = Circuit.Mach;
		const FVector LocalUp = Ship->GetActorQuat().UnrotateVector(Planet->UpAt(Ship->GetActorLocation()));
		const double Pitch = FMath::Asin(FMath::Clamp(LocalUp.X,-1.,1.));
		const double Bank = FMath::Atan2(-LocalUp.Y,LocalUp.Z);
		const bool bBenchmark = Leg==5 || Leg==7;
		if (AHUD* Overlay = PC->GetHUD()) { Overlay->bShowHUD=false; }
		if (Leg!=10 && Ship->IsThirdPersonCamera()!=bBenchmark) { Ship->SetThirdPersonCamera(bBenchmark); }
		AActor* Requested = bBenchmark || Leg==10 ? static_cast<AActor*>(Ship) : static_cast<AActor*>(Camera);
		if (PC->GetViewTarget()!=Requested) { PC->SetViewTarget(Requested); }
		if (Camera->GetAttachParentActor()!=Ship)
		{
			Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform);
		}
		const auto Lens = [&](FVector From, FVector To, double Angle)
		{
			Camera->SetActorRelativeLocation(From*100.);
			Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(To-From,FVector::UpVector).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(static_cast<float>(Angle));
		};
		const auto MoveLens = [&](double Start, double Finish, FVector A, FVector B, FVector CentreA, FVector CentreB, double Wide, double Narrow)
		{
			const double U = FMath::SmoothStep(Start,Finish,T);
			Lens(FMath::Lerp(A,B,U),FMath::Lerp(CentreA,CentreB,U),FMath::Lerp(Wide,Narrow,U));
		};
		FString CaptureName;
		const auto Shot = [&](int32 Number, double At, const TCHAR* Photo)
		{
			if (T<At || Run.Images.Num()!=Number-1 || !CaptureName.IsEmpty() || FScreenshotRequest::IsScreenshotRequested()) { return; }
			CaptureName = FString::Printf(TEXT("%02d_%s.png"),Number,Photo);
			Run.Images.Add(CaptureName);
			FScreenshotRequest::RequestScreenshot(Run.Directory/CaptureName,false,false);
		};
		const auto Ready = [&](double Seconds, int32 Count)
		{
			return T>Seconds && Run.Images.Num()==Count && CaptureName.IsEmpty() && !FScreenshotRequest::IsScreenshotRequested();
		};
		const auto Orbit = [&]()
		{
			const double Radius = Planet->Terrain().radiusM()+138000.;
			Ship->PlaceInFlight(Planet,Planet->GetActorLocation()+Run.Vertical*(Radius*100.),Run.Ahead,Run.Vertical);
			Run.bScriptedCut=true;
		};

		D.FramePeakMs = FMath::Max(D.FramePeakMs,1000.*DeltaSeconds);
		if (Wind->PressureSkin()) { D.ErrorCm = FMath::Max(D.ErrorCm,Wind->SweepErrorCm(Circuit)); }
		D.Thermal = FMath::Max(D.Thermal,Circuit.Coil);
		D.PeakPulse = FMath::Max(D.PeakPulse,Circuit.Pulse);
		D.Intake = FMath::Max(D.Intake,Circuit.Gate.Travel);
		D.Spread = FMath::Max(D.Spread,Circuit.MeanTravel());
		D.VeilFrames += Wind->Condensing() ? 1 : 0;
		if (Leg==2)
		{
			D.Cone = FMath::Max(D.Cone,Circuit.Vapour);
			D.Airspeed = FMath::Max(D.Airspeed,Air.AirspeedMps);
		}
		if (Leg==3 && Mach<.91)
		{
			D.Wing = FMath::Max(D.Wing,Circuit.Sheet);
			Run.BankDeg = FMath::Max(Run.BankDeg,FMath::Abs(FMath::RadiansToDegrees(Bank)));
		}

		ASpaceShip::FCommands Input;
		double IndexCm = -1., FingerPlaneCm = 0.;
		const FVector2D HeatTab(.443,.053);
		const FVector2D Cooling(.246,.752);
		const auto PanelPoint = [&](FVector2D UV)
		{
			const FVector2D Size = HeatPage->PhysicalSizeCm();
			return HeatPage->GetRelativeTransform().TransformPosition(FVector(0.,(.5-UV.X)*Size.X,(.5-UV.Y)*Size.Y));
		};
		const auto Reach = [&](FVector2D UV, double Start, double Aim, double Tap, double Release, const TCHAR* Key)
		{
			if (T<Start || T>Release) { return; }
			const auto View = (PanelPoint(UV)-Ship->CockpitEyeLocalM()*100.).Rotation();
			const FVector2D AimRad(FMath::DegreesToRadians(View.Yaw),FMath::DegreesToRadians(View.Pitch));
			const FVector2D Want = AimRad*FMath::SmoothStep(Start,Aim,T);
			Input.bLook=true;
			Input.Look=Want-Run.Aim;
			Run.Aim=Want;
			if (T>=Tap && D.Sequence==0)
			{
				const bool bOnButton = Ship->FocusedCockpitMfd()==0 && HeatPage->HoveredButtonId()==Key;
				Run.Check(bOnButton,FString::Printf(TEXT("phase %d pilot aimed for %s, hover %s"),Leg,Key,*HeatPage->HoveredButtonId()));
				Input.bPanelClick=bOnButton;
				D.Sequence=1;
				if (Leg==6) { D.TapSec=T; }
			}
		};
		bool bAdvance = false;
		bool bResetOrbit = false;
		bool bResetToPad = false;
		bool bFinish = false;
		FVector MeasuredEyeM = FVector::ZeroVector;
		double MeasuredFov = 0., EdgeFraction = 0.;
		if (Leg==1)
		{
			MoveLens(1.45,4.72,{7.86,3.8,1.452},{22.17,19.,7.36},{4.1,3.81,1.31},{2.,1.2,1.1},48.,58.);
			Shot(1,1.15,TEXT("induction"));
			Shot(2,4.81,TEXT("profile"));
			Reach(HeatTab,1.32,1.86,2.24,3.17,TEXT("mfd_tab_3"));
			if (Ready(5.24,2))
			{
				Run.Check(HeatPage->GetActiveMfdPage()==ESpaceMfdPage::Heat,TEXT("HEAT selected through pilot's left display"));
				Run.Check(Ship->HasWyvernRefit() && Wind->Aligned() && !Ship->IsLanded() && Ship->IsGearUp(),
					TEXT("airborne with linked nozzles and indicators"));
				Run.Check(D.bNoRig ? !Wind->PressureSkin() : Wind->PressureSkin() && Wind->Gate(0) && Wind->Gate(1)
					&& Wind->Radiator(0) && Wind->Radiator(1),TEXT("requested five-piece pressure assembly"));
				Run.Check(D.bNoVeil != Wind->HasCondensation(),TEXT("requested vapour surface"));
				Run.Check(!Circuit.Rapid && Circuit.Gate.Travel>.47 && Circuit.MeanTravel()<.13,TEXT("idle gate open in air"));
				Run.Check(D.bNoRig ? Wind->RotorUpdates()==0 : Wind->Rotor(0) && Wind->Rotor(1) && Wind->Rotor(2)
					&& Wind->Rotor(3) && Wind->RotorUpdates()>12 && Circuit.Rotor.TurnsPerSec>.15,
					FString::Printf(TEXT("impellers %.3f turns/s, %d visible transforms"),Circuit.Rotor.TurnsPerSec,Wind->RotorUpdates()));
				bAdvance=true;
			}
		}
		else if (Leg==2)
		{
			MoveLens(.3,4.77,{-25.6,18.5,10.1},{-8.2,29.,6.35},{-.5,.0,1.2},{-.7,.0,1.4},58.,58.);
			if (T>.52)
			{
				Input.PitchRad = (.033-Pitch)*2.04*DeltaSeconds;
				Input.Forward = T>2.84 || Mach<.7 ? 1. : FMath::Clamp((Speed+486.*(1.047-Mach))/Limit,.06,1.);
			}
			if ((Mach>.948 && Circuit.Vapour>.14) || T>1.95) { Shot(3,.8,TEXT("crossing")); }
			Shot(4,2.53,TEXT("front"));
			Shot(5,4.23,TEXT("compressor"));
			if (Ready(4.56,5))
			{
				Run.Check(D.PeakPulse>.31 && D.Airspeed>373.,FString::Printf(
					TEXT("single Mach crossing pulse %.3f, %.1f m/s airspeed"),D.PeakPulse,D.Airspeed));
				Run.Check(D.Cone>.20 && D.Intake>.5,FString::Printf(TEXT("peak condensation %.3f gate %.3f"),D.Cone,D.Intake));
				Run.Check(D.bNoVeil ? D.VeilFrames==0 : D.VeilFrames>3,TEXT("visible condensation follows local humidity"));
				bAdvance=true;
			}
		}
		else if (Leg==3)
		{
			MoveLens(.14,4.6,{-30.,11.,7.54},{-8.6,15.6,5.84},{-1.,0.,1.28},{.56,6.62,1.36},56.,54.);
			Input.bBrake = T<1. && Speed>298.;
			Input.Forward = Input.bBrake ? 0. : FMath::Clamp(257./Limit,.15,.94);
			Input.PitchRad = (.055-Pitch)*2.05*DeltaSeconds;
			if (T>.55 && T<4.71) { Input.YawRad = .529*DeltaSeconds; }
			Shot(6,2.12,TEXT("bank"));
			Shot(7,4.39,TEXT("cuff"));
			if (Ready(4.94,7))
			{
				Run.Check(D.Wing>.15 && Run.BankDeg>22.,FString::Printf(TEXT("subsonic bank %.1f degrees, wing vapour %.3f"),
					Run.BankDeg,D.Wing));
				bAdvance=bResetOrbit=true;
			}
		}
		else if (Leg==4)
		{
			// Sweep a constant radius. A straight chord from nose to stern
			// passes straight through the wing at its halfway point.
			const double U = FMath::SmoothStep(.89,6.77,T);
			const double Az = FMath::DegreesToRadians(32.+133.*U);
			Lens({31.2*FMath::Cos(Az),31.2*FMath::Sin(Az),7.85+8.4*FMath::Sin(UE_DOUBLE_PI*U)},
				{1.6-2.4*U,0.,1.07},54.);
			Shot(8,.86,TEXT("nose"));
			Shot(9,4.04,TEXT("shoulders"));
			Shot(10,6.77,TEXT("silhouette"));
			if (Ready(7.12,10))
			{
				Run.Check(Motion.Density<.00001 && Circuit.Gate.Travel==0. && !Wind->Condensing(),
					TEXT("pressure veil absent with sealed gates in orbit"));
				bAdvance=bResetOrbit=true;
			}
		}
		else if (bBenchmark)
		{
			const bool bRapid = Leg==7;
			auto& Trial = D.Trial[bRapid ? 1 : 0];
			if (T>=1.12 && Trial.Started<0.)
			{
				Trial.Started=T;
				Trial.Before=Motion.Reserve;
				Trial.Density=Motion.Density;
				Trial.Limit=Limit;
				Trial.Initial=Speed;
				Trial.Gear=Ship->GearState();
				Run.Check(bRapid==Circuit.Rapid && Trial.Before>.997 && Speed<2. && Ship->IsGearUp()
					&& Ship->IsRampShut() && Air.Density==0.,TEXT("requested mode, full reserve, stationary in vacuum"));
			}
			if (Trial.Started>=0.)
			{
				if (T-Trial.Started<2.)
				{
					Input.Forward=1.;
					Input.bBurn=true;
					Trial.Boost=FMath::Max(Trial.Boost,Motion.Boost);
					Trial.Reach=FMath::Max(Trial.Reach,LiftRig->PlumeM(0));
				}
				else if (Trial.Released<0.)
				{
					Trial.Released=T;
					Trial.After=Motion.Reserve;
					Trial.Speed=Speed;
				}
				else if (!Trial.bMeasured)
				{
					Trial.CoastS+=spaceflight::MotionSeconds(DeltaSeconds);
					if (Trial.CoastS>=1.21)
					{
						Trial.bMeasured=true;
						Trial.Gain=Motion.Reserve-Trial.After;
						Trial.Rate=Trial.Gain/Trial.CoastS;
						Run.Check(Trial.Before-Trial.After>.32 && Trial.Gain>.072 && Trial.Speed>375.,
							FString::Printf(TEXT("%s burn %.3fs boost %.3f V %.1f m/s plume %.2f m coast %.3fs rate %.4f/s"),
								bRapid ? TEXT("rapid") : TEXT("auto"),Trial.Released-Trial.Started,Trial.Boost,Trial.Speed,
								Trial.Reach,Trial.CoastS,Trial.Rate));
						Run.Check(D.bNoFlame || Trial.Reach>4.9,TEXT("expansion downstream of both exhaust lips"));
					}
				}
			}
			Shot(bRapid ? 16 : 11,2.76,bRapid ? TEXT("rapid_burn") : TEXT("auto_burn"));
			Shot(bRapid ? 17 : 12,3.85,bRapid ? TEXT("rapid_coast") : TEXT("auto_coast"));
			if (Trial.bMeasured && Ready(4.7,bRapid ? 17 : 12))
			{
				if (bRapid)
				{
					const auto& Auto=D.Trial[0];
					Run.Check(FMath::Abs(Trial.Limit-Auto.Limit)<.01 && Trial.Density==Auto.Density && Trial.Gear==Auto.Gear
						&& FMath::Abs(Trial.Initial-Auto.Initial)<1.,TEXT("matched start, speed limit, leg position and air mass"));
					Run.Check(Auto.Boost>.96 && Trial.Boost>.79 && Trial.Boost<.826 && Trial.Speed<Auto.Speed*.963,
						FString::Printf(TEXT("RAPID bounds boost and trades %.2f%% of speed at release"),100.*(1.-Trial.Speed/FMath::Max(1.,Auto.Speed))));
					Run.Check(Trial.Rate>1.25*Auto.Rate,FString::Printf(TEXT("RAPID recovers %.2f%% more charge per second"),
						100.*(Trial.Rate/FMath::Max(Auto.Rate,.001)-1.)));
				}
				bAdvance=bResetOrbit=true;
			}
		}
		else if (Leg==6)
		{
			const auto Normal=Ship->GetActorQuat().UnrotateVector(HeatPage->GetForwardVector());
			const double S=FMath::SmoothStep(1.12,1.87,T)*(1.-FMath::SmoothStep(2.38,3.18,T));
			FollowWyvernFinger(HeatPage->GetRelativeTransform(),S,Lens);
			Reach(Cooling,.37,1.19,1.73,2.64,TEXT("mfd_heat_rapid"));
			Shot(13,1.07,TEXT("auto_heat"));
			if (D.TapSec>0. && T>D.TapSec && T<D.TapSec+.65)
			{
				if (Circuit.Rapid && D.SwitchedSec<0.) { D.SwitchedSec=T; }
				if (Walker->Animation() && Walker->GetMesh())
				{
					const FHelmPilotHand Hand(*Ship,*Walker->GetMesh(),*Walker->Animation(),false);
					const FVector Miss=Hand.IndexTip-PanelPoint(HeatPage->HoverUV());
					IndexCm=Miss.Size();
					FingerPlaneCm=Miss.Dot(Normal);
					if (T-D.TapSec>.17 && T-D.TapSec<.47) { D.ClosestCm=FMath::Min(D.ClosestCm,IndexCm); }
				}
			}
			if ((Circuit.Rapid && IndexCm>=0. && IndexCm<3.) || T>2.24) { Shot(14,1.92,TEXT("touch")); }
			Shot(15,3.25,TEXT("rapid_heat"));
			if (Ready(4.02,15) && Motion.Reserve>.999)
			{
				const double Delay=D.SwitchedSec-D.TapSec;
				Run.Check(Circuit.Rapid && Delay>.213 && Delay<.49 && D.ClosestCm<2.,
					FString::Printf(TEXT("coolant selector changed after %.3fs, fingertip %.2f cm"),Delay,D.ClosestCm));
				Run.Check(Circuit.Pump>.213 && HeatPage->HasLeasedRenderTarget(),TEXT("lit screen and coolant pump online"));
				bAdvance=bResetOrbit=true;
			}
		}
		else if (Leg==8)
		{
			MoveLens(.5,3.28,{-14.36,11.07,6.43},{-15.48,5.19,4.89},{-7.97,5.1,2.47},{-9.27,4.99,2.05},49.,61.);
			if (T>3.51)
			{
				MoveLens(3.51,5.79,{-15.48,5.19,4.89},{-17.53,18.82,6.67},{-9.27,4.99,2.05},{-7.89,3.47,1.62},61.,62.);
			}
			Reach(Cooling,.04,.45,.67,1.25,TEXT("mfd_heat_rapid"));
			Input.Forward=T>1.31 ? .61 : 0.;
			Input.YawRad=T>1.39 && T<3.17 ? -.47*DeltaSeconds : 0.;
			Input.bBurn=T>4.;
			if (Input.bBurn) { Input.Forward=1.; }
			Shot(18,1.14,TEXT("exchanger"));
			Shot(19,3.17,TEXT("slew"));
			Shot(20,5.68,TEXT("vacuum"));
			if (Ready(6.01,20))
			{
				Run.Check(!Circuit.Rapid,TEXT("AUTO restored through HEAT"));
				Run.Check(D.Thermal>.47 && D.Spread>.91,FString::Printf(TEXT("heat %.3f, maximum travel %.3f"),D.Thermal,D.Spread));
				D.Retained=Circuit.Coil;
				bAdvance=bResetToPad=true;
			}
		}
		else if (Leg==9)
		{
			if (T<2.59)
			{
				Lens({-13.79,9.88,4.85},{-8.,5.76,2.92},55.);
			}
			else if (T<4.39) { Lens({7.86,3.8,1.452},{4.1,3.81,1.31},48.); }
			else { Lens({20.41,21.85,3.54},{2.,0.,1.21},58.); }
			D.HotPad=FMath::Max(D.HotPad,Circuit.Coil);
			if (T>3.5 && D.Parked<0)
			{
				D.Parked=Wind->CoolingUpdates();
				D.ParkedRotors=Wind->RotorUpdates();
			}
			Shot(21,.32,TEXT("fold"));
			Shot(22,3.77,TEXT("closed"));
			Shot(23,6.42,TEXT("parked"));
			if (Ready(6.8,23))
			{
				Run.Check(Ship->IsLanded() && Ship->SpeedMps()<.5 && !Wind->Condensing(),TEXT("parked with cold exhaust"));
				Run.Check(Circuit.MeanTravel()==0. && Circuit.Gate.Travel==0. && Circuit.Actuation<.001
					&& Circuit.Pump<.001 && D.Parked==Wind->CoolingUpdates(),TEXT("motion reaches both stops without recurring transform writes"));
				Run.Check(Circuit.Rotor.TurnsPerSec==0. && Wind->RotorUpdates()==D.ParkedRotors,TEXT("compressors stopped on the pad"));
				Run.Check(D.HotPad>.34 && D.Retained>.41 && Circuit.Coil<.025,FString::Printf(
					TEXT("residual heat before pad %.3f on pad %.3f after %.2fs %.3f"),D.Retained,D.HotPad,T,Circuit.Coil));
				Run.Check(D.bNoRig || (D.ErrorCm<.20 && Wind->CoolingUpdates()>42),FString::Printf(
					TEXT("peak measured tip error %.4f cm, %d actuator changes, %d veil changes, mean %.4f ms peak %.4f ms, frame peak %.2f ms"),
					D.ErrorCm,Wind->CoolingUpdates(),Wind->VapourUpdates(),Wind->MeanMs(),Wind->PeakMs(),D.FramePeakMs));
				bAdvance=bResetOrbit=true;
			}
		}
		else
		{
			// Exercise V through the normal command path. Inspect the broadside
			// and the bow using a continuous drag, release and press V again.
			if ((D.Sequence==0 && T>.54) || (D.Sequence==1 && T>7.82))
			{
				Input.bSwapView=true;
				++D.Sequence;
			}
			if (T>1.35 && T<6.15)
			{
				const FVector2D Want(3.091*FMath::SmoothStep(1.35,5.04,T),
					.91*FMath::SmoothStep(1.35,3.14,T)-1.37*FMath::SmoothStep(3.14,5.37,T));
				Input.bLook=true;
				Input.Look=Want-Run.Aim;
				Run.Aim=Want;
			}
			const UCameraComponent* PilotEye=Ship->FindComponentByClass<UCameraComponent>();
			if (PilotEye && T>.16)
			{
				// Measure the solved lens instead of inferring its path from
				// the selected mode. The former blend crossed the seat and roof.
				const FTransform Pose=PilotEye->GetRelativeTransform();
				MeasuredEyeM=Pose.GetLocation()*.01;
				MeasuredFov=PilotEye->FieldOfView;
				const bool bOutside=FVector::Dist(MeasuredEyeM,Ship->Class().HullMiddleM)>15.;
				if (bOutside!=D.bOutside) { ++D.ViewChanges; D.bOutside=bOutside; }
				if (bOutside)
				{
					++D.ExteriorViews;
					D.ForwardM=FMath::Max(D.ForwardM,MeasuredEyeM.X);
					D.BeamM=FMath::Max(D.BeamM,FMath::Abs(MeasuredEyeM.Y));
					const double HalfWidth=FMath::Tan(FMath::DegreesToRadians(.5*MeasuredFov));
					wyvern::view::Visit(Ship->GearState(),Ship->RampState(),[&](const planet::Vec3d& Point)
					{
						const auto P=Pose.InverseTransformPosition(FVector(Point.x,Point.y,Point.z)*100.);
						const double FarEdge=FMath::Max(FMath::Abs(P.Y),FMath::Abs(P.Z)*16./9.);
						EdgeFraction=FMath::Max(EdgeFraction,FarEdge/FMath::Max(1.,P.X*HalfWidth));
					});
					D.MaxEdge=FMath::Max(D.MaxEdge,EdgeFraction);
				}
				else if (FVector::Dist(MeasuredEyeM,Ship->CockpitEyeLocalM())<.46) { ++D.InteriorViews; }
				else { ++D.UnsafeViews; }
			}
			Shot(24,1.13,TEXT("chase"));
			Shot(25,3.22,TEXT("banks"));
			Shot(26,5.46,TEXT("bows"));
			Shot(27,7.48,TEXT("recenter"));
			Shot(28,8.69,TEXT("helm"));
			if (Ready(9.01,28))
			{
				Run.Check(D.Sequence==2 && D.ViewChanges==2 && !Ship->IsThirdPersonCamera() && !D.bOutside
					&& D.InteriorViews>=8 && D.ExteriorViews>=44 && D.BeamM>15. && D.ForwardM>15.,
					FString::Printf(TEXT("V toggled %d times, %d cockpit, %d outside, eye %.1f m across and %.1f m forward"),
					D.ViewChanges,D.InteriorViews,D.ExteriorViews,D.BeamM,D.ForwardM));
				Run.Check(!Ship->UsesWyvernView() || (D.UnsafeViews==0 && D.MaxEdge<.94),
					FString::Printf(TEXT("lens crossed hull for %d frames, peak screen fraction %.3f at 16:9"),D.UnsafeViews,D.MaxEdge));
				bFinish=true;
			}
		}

		if (!CaptureName.IsEmpty() || T>=Run.NextSample || bAdvance || bFinish || IndexCm>=0. || Leg==10)
		{
			auto Record = MakeShared<FJsonObject>();
			Record->SetNumberField(TEXT("phase"),Leg);
			Record->SetNumberField(TEXT("time_s"),T);
			Record->SetNumberField(TEXT("frame_ms"),1000.*DeltaSeconds);
			Record->SetNumberField(TEXT("height_m"),Ship->AltitudeM());
			Record->SetNumberField(TEXT("speed_mps"),Speed);
			Record->SetNumberField(TEXT("airspeed_mps"),Air.AirspeedMps);
			Record->SetNumberField(TEXT("density"),Air.Density);
			Record->SetNumberField(TEXT("mach"),Mach);
			Record->SetNumberField(TEXT("dynamic_kpa"),Air.PressureKPa);
			Record->SetNumberField(TEXT("bank_deg"),FMath::RadiansToDegrees(Bank));
			Record->SetNumberField(TEXT("boost"),Motion.Boost);
			Record->SetNumberField(TEXT("reserve"),Motion.Reserve);
			Record->SetNumberField(TEXT("recharge_per_s"),Motion.RechargeRate);
			Record->SetBoolField(TEXT("rapid"),Circuit.Rapid);
			if (Leg==6)
			{
				Record->SetNumberField(TEXT("command_s"),D.TapSec);
				Record->SetNumberField(TEXT("switched_s"),D.SwitchedSec);
				if (IndexCm>=0.)
				{
					Record->SetNumberField(TEXT("fingertip_cm"),IndexCm);
					Record->SetNumberField(TEXT("tip_from_glass_cm"),FingerPlaneCm);
				}
			}
			Record->SetNumberField(TEXT("duty"),Circuit.Pump);
			Record->SetNumberField(TEXT("retained"),Circuit.Coil);
			Record->SetNumberField(TEXT("inlet"),Circuit.Gate.Travel);
			Record->SetNumberField(TEXT("inlet_area"),spaceflight::induction::Exposed(Circuit.Gate.Travel));
			Record->SetNumberField(TEXT("inlet_port_lm"),Wind->InletLight(0));
			Record->SetNumberField(TEXT("inlet_starboard_lm"),Wind->InletLight(1));
			Record->SetNumberField(TEXT("impeller_hz"),Circuit.Rotor.TurnsPerSec);
			Record->SetNumberField(TEXT("impeller_rad"),Circuit.Rotor.PhaseRad);
			Record->SetNumberField(TEXT("impeller_changes"),Wind->RotorUpdates());
			Record->SetNumberField(TEXT("port"),Circuit.Panel[0].Travel);
			Record->SetNumberField(TEXT("starboard"),Circuit.Panel[1].Travel);
			Record->SetNumberField(TEXT("actuation"),Circuit.Actuation);
			Record->SetNumberField(TEXT("pulse"),Circuit.Pulse);
			Record->SetNumberField(TEXT("cone"),Circuit.Vapour);
			Record->SetNumberField(TEXT("sheet"),Circuit.Sheet);
			Record->SetBoolField(TEXT("visible"),Wind->Condensing());
			Record->SetNumberField(TEXT("plume_l_m"),LiftRig->PlumeM(0));
			Record->SetNumberField(TEXT("plume_r_m"),LiftRig->PlumeM(1));
			Record->SetNumberField(TEXT("peak_tip_error_cm"),D.ErrorCm);
			Record->SetNumberField(TEXT("actuator_changes"),Wind->CoolingUpdates());
			Record->SetNumberField(TEXT("veil_changes"),Wind->VapourUpdates());
			Record->SetNumberField(TEXT("rig_mean_ms"),Wind->MeanMs());
			Record->SetBoolField(TEXT("on_pad"),Ship->IsLanded());
			Record->SetBoolField(TEXT("chase"),Ship->IsThirdPersonCamera());
			if (Leg==10)
			{
				Record->SetBoolField(TEXT("framing"),Ship->UsesWyvernView());
				Record->SetBoolField(TEXT("press_v"),Input.bSwapView);
				Record->SetBoolField(TEXT("orbiting"),Ship->IsOrbitingShip());
				Record->SetNumberField(TEXT("eye_x_m"),MeasuredEyeM.X);
				Record->SetNumberField(TEXT("eye_y_m"),MeasuredEyeM.Y);
				Record->SetNumberField(TEXT("eye_z_m"),MeasuredEyeM.Z);
				Record->SetNumberField(TEXT("hfov"),MeasuredFov);
				Record->SetNumberField(TEXT("edge_fraction"),EdgeFraction);
				Record->SetNumberField(TEXT("unsafe_frames"),D.UnsafeViews);
			}
			if (!CaptureName.IsEmpty()) { Record->SetStringField(TEXT("image"),CaptureName); }
			Run.Samples.Add(MakeShared<FJsonValueObject>(Record));
			Run.NextSample=T+.041;
		}
		if (bResetOrbit) { Orbit(); Input={}; }
		if (bResetToPad)
		{
			Ship->ParkOnPad(Planet,Outpost->Pads()[0]);
			Ship->SnapParts(1.,0.);
			Input={};
			Run.bScriptedCut=true;
		}
		Ship->Script=Input;
		if (bAdvance) { Advance(); }
		else if (bFinish) { Run.Next(*Camera); }
