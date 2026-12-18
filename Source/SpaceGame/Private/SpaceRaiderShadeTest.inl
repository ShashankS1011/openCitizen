		// Run on a clear or wet pad. Preserve the original weather test
		// and its shot timings when -CheckShade is absent.
		namespace H = wyvern::helm;
		using FilterMode = spaceflight::canopy::FilterMode;
		const auto& Shade = Glass->Filter;
		if (!Walker->Animation() || !Walker->GetMesh() || !Ship->HasWindowControls() || !Ship->CockpitMfd(0)
			|| !Glass->Cap(false) || !Glass->Cap(true) || !Glass->Pointer(false) || !Glass->Pointer(true))
		{
			Run.Check(false,TEXT("matching windscreen kit, status gauges and animated pilot present"));
			Run.Next(*Camera);
			return;
		}
		const auto LookAt = [&](const FVector2D& Want,double From,double Until)
		{
			const auto Target = FMath::Lerp(Run.ShadeStart,Want,FMath::SmoothStep(From,Until,T));
			Input.bLook = true;
			Input.Look = Target-Run.Aim;
			Run.Aim = Target;
		};
		const auto CheckIndex = [&](bool bRight)
		{
			const auto& Mount=Ship->CockpitMfd(bRight ? 1 : 0)->GetRelativeTransform();
			const auto Marker=Mount.InverseTransformPosition(Glass->Pointer(bRight)->GetRelativeLocation());
			const double Value = bRight ? Film.Heat : Shade.Tint;
			const double Error = FVector::Dist(Marker,FVector(1.2,(bRight ? -1. : 1.)*(1.5+13.9*Value),12.4));
			Run.Check(Error<.03,FString::Printf(TEXT("%s witness to film %.3f cm"),bRight ? TEXT("heat") : TEXT("filter"),Error));
		};
		const auto Orbit = [&](bool bIntoSun)
		{
			// Face just below and off the optical axis of the actual star.
			// If the launch field is in eclipse, choose an orbital point
			// which has cleared the local limb, preserving time of day.
			const FVector Here = Run.FieldCm+Run.Vertical*13800000.;
			const auto Star = PlanetUnreal::Direction(planet::normalized(SunPlace()-PlanetUnreal::ToPlanetPosition(Here)));
			FVector Rim = FVector::VectorPlaneProject(Run.Vertical,Star).GetSafeNormal();
			if (Rim.IsNearlyZero()) { Rim=FVector::VectorPlaneProject(Run.Ahead,Star).GetSafeNormal(); }
			const FVector Place = Run.Vertical.Dot(Star)<-.2 ?
				Planet->GetActorLocation()+Rim*FVector::Dist(Here,Planet->GetActorLocation()) : Here;
			const FVector Nose = (Star-.153*Rim+.265*FVector::CrossProduct(Rim,Star)).GetSafeNormal();
			Ship->PlaceInFlight(Planet,Place,bIntoSun ? Nose : -Nose,Rim);
			Ship->SetThirdPersonCamera(false);
			PC->SetViewTarget(Ship);
			Run.bScriptedCut = true;
			Run.Aim = FVector2D::ZeroVector;
			Input = {};
		};
		if (TestPhase==1)
		{
			if (T>2.6) { Capture(TEXT("01_header")); }
			if (T>2.95 && TestNote==0)
			{
				Run.Check(Ship->ShowsFlightHints() && Shade.Mode==FilterMode::Automatic,TEXT("context guidance and automatic optics on entry"));
				Input.bToggleHints = true;
				++TestNote;
			}
			if (T>5.27) { Capture(TEXT("02_instruments")); }
			if (T>5.6)
			{
				Run.Check(!Ship->ShowsFlightHints(),TEXT("routine keys hidden"));
				CheckIndex(false);
				Next();
			}
		}
		else if (TestPhase==2 || TestPhase==4 || TestPhase==6 || TestPhase==8 || TestPhase==9)
		{
			const bool bRight = TestPhase==4 || TestPhase==8;
			const int32 Switch = bRight ? H::Demist : H::Tint;
			const int32 State = bRight ? static_cast<int32>(Film.Heater) : static_cast<int32>(Shade.Mode);
			auto& Contact=Run.Window;
			const auto* Screen = Ship->CockpitMfd(H::Display(Switch));
			const auto Face = H::ContactCm(Switch);
			const FVector Button = Screen->GetRelativeTransform().TransformPosition(FVector(Face.x,Face.y,Face.z));
			const FRotator AimDeg = (Button-Ship->CockpitEyeLocalM()*100.).Rotation();
			LookAt({FMath::DegreesToRadians(AimDeg.Yaw),FMath::DegreesToRadians(AimDeg.Pitch)},.075,TestPhase==9 ? .97 : .74);
			if (T>1.02 && (TestPhase==2 || TestPhase==4))
			{
				Capture(bRight ? TEXT("07_heater") : TEXT("03_selector"));
			}
			if (T>1.33 && TestNote==0)
			{
				Run.Check(Ship->FocusedCockpitSwitch()==Switch && !Ship->ShowsFlightHints() && !Ship->CockpitSwitchAction().IsEmpty(),
					FString::Printf(TEXT("phase %d actionable %s with routine hints off"),TestPhase,*Ship->CockpitSwitchAction()));
				Input.bPanelClick = true;
				Contact.PreviousState = State;
				Contact.ClickSec = T;
				Contact.Timeline = MakeShared<FJsonObject>();
				Contact.Timeline->SetNumberField(TEXT("phase"),TestPhase);
				Contact.Timeline->SetStringField(TEXT("control"),bRight ? TEXT("HEAT") : TEXT("TINT"));
				Contact.Timeline->SetNumberField(TEXT("click_s"),T);
				Run.ContactTimeline.Add(MakeShared<FJsonValueObject>(Contact.Timeline));
				++TestNote;
			}
			if (Contact.Timeline && Contact.Time>=0.)
			{
				++Contact.Samples;
				Contact.PeakTravelMm = FMath::Max(Contact.PeakTravelMm,Contact.TravelMm);
				if (Contact.ErrorCm<4. && !Contact.Timeline->HasField(TEXT("reach_ms")))
				{
					Contact.Timeline->SetNumberField(TEXT("reach_ms"),1000.*(T-Contact.ClickSec));
				}
				if (Contact.Time>=.235 && Contact.ErrorCm<Run.MinTipErrorCm)
				{
					Run.MinTipErrorCm = Contact.ErrorCm;
					Contact.Timeline->SetNumberField(TEXT("closest_ms"),1000.*(T-Contact.ClickSec));
					Contact.Timeline->SetNumberField(TEXT("best_glove_cm"),Contact.ErrorCm);
				}
			}
			else if (Contact.Samples>0 && !Contact.Timeline->HasField(TEXT("release_ms")))
			{
				Contact.Timeline->SetNumberField(TEXT("release_ms"),1000.*(T-Contact.ClickSec));
				Contact.Timeline->SetNumberField(TEXT("peak_mm"),Contact.PeakTravelMm);
				Contact.Timeline->SetNumberField(TEXT("frames"),Contact.Samples);
			}
			if (Contact.PreviousState>=0 && State!=Contact.PreviousState && !Contact.bLatched)
			{
				Contact.bLatched=true;
				Contact.Timeline->SetNumberField(TEXT("close_ms"),1000.*(T-Contact.ClickSec));
				Contact.Timeline->SetNumberField(TEXT("arm_at_close_ms"),1000.*Contact.Time);
				Contact.Timeline->SetNumberField(TEXT("glove_cm"),Contact.ErrorCm);
				Contact.Timeline->SetNumberField(TEXT("plunger_mm"),Contact.TravelMm);
				Contact.Timeline->SetNumberField(TEXT("dial_deg"),Contact.RollDeg);
				Contact.Timeline->SetNumberField(TEXT("state"),State);
				const double Edge=H::WindowStroke::Close(Switch);
				Run.Check(Contact.Time>=Edge-.001 && Contact.Time<Edge+.105 && Contact.ErrorCm<5.
					&& (bRight ? Contact.TravelMm>2.3 : FMath::Abs(Contact.TravelMm)<.015),
					FString::Printf(TEXT("phase %d switch closed %.3fs with glove %.2fcm, %.1fmm, %.1fdeg"),
						TestPhase,Contact.Time,Contact.ErrorCm,Contact.TravelMm,Contact.RollDeg));
			}
			if (T>(bRight ? 1.665 : 1.719))
			{
				Capture(TestPhase==2 ? TEXT("04_dark_detent") : TestPhase==4 ? TEXT("08_heating")
					: TestPhase==6 ? TEXT("10_clear_detent") : TestPhase==8 ? TEXT("12_cooling") : TEXT("13_auto_detent"));
			}
			if (T>2.81)
			{
				Run.Check(Contact.bLatched && Run.MinTipErrorCm<4. && Contact.Timeline->HasField(TEXT("release_ms")),
					FString::Printf(TEXT("phase %d glove to moving switch %.2f cm, %d frames to release"),TestPhase,Run.MinTipErrorCm,Contact.Samples));
				const bool bApplied = TestPhase==2 ? Shade.Mode==FilterMode::Shade && Shade.Tint>.96
					: TestPhase==4 ? Film.Heater && Film.Heat>.53
					: TestPhase==6 ? Shade.Mode==FilterMode::Clear && Shade.Tint<.025
					: TestPhase==8 ? !Film.Heater && Film.Heat<.8 : Shade.Mode==FilterMode::Automatic;
				Run.Check(bApplied,FString::Printf(TEXT("phase %d tint %.3f heat %.3f"),TestPhase,Shade.Tint,Film.Heat));
				CheckIndex(bRight);
				if (TestPhase==9)
				{
					Orbit(true);
					Input.bToggleHints = true;
				}
				Next();
			}
		}
		else if (TestPhase==3 || TestPhase==5 || TestPhase==7)
		{
			// The tint and heater scales sit on the inboard display lips
			// now. Follow the live end of the appropriate indicator.
			const FVector Needle=Glass->Pointer(TestPhase==5)->GetRelativeLocation();
			const FRotator ViewDeg=(Needle-Ship->CockpitEyeLocalM()*100.).Rotation();
			const FVector2D Gauge(FMath::DegreesToRadians(ViewDeg.Yaw),FMath::DegreesToRadians(ViewDeg.Pitch));
			if (TestPhase==5) { LookAt(Gauge,.065,1.04); }
			else if (TestPhase==7 || T<1.68) { LookAt(FVector2D::ZeroVector,.075,.86); }
			else
			{
				Run.ShadeStart = FVector2D::ZeroVector;
				LookAt(Gauge,1.68,2.47);
			}
			if (TestPhase==3 && T>1.25) { Capture(TEXT("05_shaded")); }
			if (TestPhase==3 && T>2.89) { Capture(TEXT("06_tint_scale")); }
			if (TestPhase==5 && T>2.78) { Capture(TEXT("09_warm_scale")); }
			if (TestPhase==7 && T>1.25) { Capture(TEXT("11_clear")); }
			if (T>(TestPhase==7 ? 1.83 : 3.31))
			{
				if (TestPhase==5) { Run.Check(Film.Heater && Film.Heat>.962,TEXT("film warmed while the dial held full shade")); }
				CheckIndex(false);
				CheckIndex(true);
				Next();
			}
		}
		else if (TestPhase==10)
		{
			if (T>3.65) { Capture(TEXT("14_sunward")); }
			if (T>4.05)
			{
				Run.Check(Ship->ShowsFlightHints(),TEXT("routine hints restored"));
				Run.Check(Air.Column<.005 && Shade.Beam>.89 && Shade.Tint>.709,
					FString::Printf(TEXT("orbital sunlight %.2f filter %.2f"),Shade.Beam,Shade.Tint));
				CheckIndex(false);
				Orbit(false);
				Next();
			}
		}
		else
		{
			if (T>3.5) { Capture(TEXT("15_sun_astern")); }
			Input.bGlancePort = T>3.87;
			if (T>5.24) { Capture(TEXT("16_reader_light")); }
			if (T>5.63)
			{
				Run.Check(Shade.Tint<.025 && Film.Heat<.045 && !Film.Heater,
					FString::Printf(TEXT("sun astern, released filter %.2f heat %.2f"),Shade.Tint,Film.Heat));
				CheckIndex(false);
				CheckIndex(true);
				Run.Next(*Camera);
			}
		}
