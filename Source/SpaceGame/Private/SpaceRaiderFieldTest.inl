// A ridge and a flatter shelf high above the Arden valley. The ground
// is not stamped or levelled. After the initial hover placement, run the
// entire rejection, landing, opening and walk-out with player inputs.
void ASpaceGameMode::TickRaiderFieldTest(const float DeltaSeconds)
{
	using Status = spaceflight::field::Status;
	FRaiderAirRun& Run = *RaiderAirRun;
	auto* PC = GetWorld()->GetFirstPlayerController();
	const auto Next = [this,&Run]()
	{
		++TestPhase;
		TestNote = 0;
		Run.Timer = Run.NextSample = 0.;
		Run.Aim = FVector2D::ZeroVector;
	};

	if (TestPhase == 0)
	{
		if (!StandingReady(DeltaSeconds,TEXT("raider-field"))) { return; }
		if (!Planet || !Outpost || !SpaceShips::Has(TEXT("wyvern_v7")))
		{
			Run.Check(false,TEXT("Arden, Valehaven and Wyvern available"));
			Run.Next(*Camera);
			return;
		}
		if (Ship->Class().Id != TEXT("wyvern_v7")) { Ship->SetClass(TEXT("wyvern_v7")); }
		const double Radius = Planet->Terrain().radiusM();
		const auto Valley = planet::kArdenValley;
		const auto East = planet::normalized(planet::cross(Valley,planet::Vec3d(0.,0.,1.)));
		const auto North = planet::cross(East,Valley);
		const auto Shelf = planet::normalized(Valley*Radius + North*12880.);
		const auto Ridge = planet::normalized(Shelf*Radius + East*235.);
		const auto GroundAt = [this,Radius](const planet::Vec3d& Dir)
		{
			return Planet->FromPlanetM(Dir*(Radius+Planet->Terrain().heightAt(Dir)));
		};
		const FVector Here = GroundAt(Ridge);
		Run.FieldCm = GroundAt(Shelf)-Planet->GetActorLocation();
		Run.RidgeOffsetCm = Here-Planet->GetActorLocation();
		Run.Vertical = PlanetUnreal::Direction(Shelf);
		Run.Ahead = PlanetUnreal::Direction(East*-1.);
		Run.Across = Run.Vertical.Cross(Run.Ahead);
		Run.Check(FVector::Distance(Here,Outpost->GetActorLocation()) > 900000., TEXT("unprepared ridge beyond town"));
		Ship->PlaceInFlight(Planet, Here + PlanetUnreal::Direction(Ridge)*4200., Run.Ahead, PlanetUnreal::Direction(Ridge));
		Ship->SeatPilot(Walker);
		Ship->SetThirdPersonCamera(false);
		Ship->SetLightChannel(ASpaceShip::ELightChannel::GearFloods,1);
		Ship->Script = ASpaceShip::FCommands();
		Walker->SetShip(Ship);
		PC->SetViewTarget(Ship);
		Next();
		return;
	}

	const int32 PhaseNumber = TestPhase;
	const double T = Run.Timer;
	const auto* Rig = Ship->LandingEquipment();
	auto* StatusScreen = Ship->CockpitMfd(1);
	const FVector Origin = Planet->GetActorLocation();
	const FVector Up = Planet->UpAt(Ship->GetActorLocation());
	const FVector Here = Ship->GetActorLocation()-Origin;
	const FVector Speed = Ship->Velocity()*.01;
	const FVector Local = Ship->ToShipM(Walker->GetActorLocation());
	const double Range = FVector::VectorPlaneProject(Here-Run.FieldCm,Run.Vertical).Size()*.01;
	const double Gap = Ship->LandingGapM();
	const auto& Map = Ship->LandingSurvey();
	if (!Rig || !StatusScreen || (PhaseNumber<8 && !Ship->HasPilot()) || T > 32.)
	{
		Run.Check(false,FString::Printf(TEXT("field phase %d, gear %d screen %d pilot %d, gap %.2f m range %.2f m, local %.1f %.1f"),
			PhaseNumber,Rig!=nullptr,StatusScreen!=nullptr,Ship->HasPilot(),Gap,Range,Local.X,Local.Y));
		Run.Next(*Camera);
		return;
	}
	const auto View = [PC](AActor* Actor,bool bHud)
	{
		if (PC->GetViewTarget()!=Actor) { PC->SetViewTarget(Actor); }
		if (AHUD* Overlay = PC->GetHUD()) { Overlay->bShowHUD = bHud; }
	};
	const auto Outside = [this,&View](const FVector& FromM,const FVector& AtM,float Fov)
	{
		if (Camera->GetAttachParentActor()!=Ship)
		{
			Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform);
		}
		Camera->SetActorRelativeLocation(FromM*100.);
		Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(AtM-FromM,FVector::UpVector).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Fov);
		View(Camera,false);
	};
	const TCHAR* Picture = nullptr;
	const auto Shot = [&Run,&Picture](const TCHAR* Name)
	{
		const FString File = FString(Name)+TEXT(".png");
		if (Picture || Run.Images.Contains(File) || FScreenshotRequest::IsScreenshotRequested()) { return; }
		Picture = Name;
		Run.Images.Add(File);
		FScreenshotRequest::RequestScreenshot(Run.Directory/File,false,false);
	};

	ASpaceShip::FCommands Fly;
	ASpaceCharacter::FCommands Walk;
	const auto Inspect = [this,&Run,&Fly,StatusScreen]()
	{
		const FVector Point = StatusScreen->GetRelativeTransform().TransformPosition(FVector(0.,-6.,2.1));
		const FRotator Angles = (Point-Ship->CockpitEyeLocalM()*100.).Rotation();
		const FVector2D Want(FMath::DegreesToRadians(Angles.Yaw),FMath::DegreesToRadians(Angles.Pitch));
		Fly.bLook = true;
		Fly.Look = Want-Run.Aim;
		Run.Aim = Want;
	};
	const auto FlyTo = [this,&Fly,&Here,&Speed,&Up](const FVector& PointCm,double HeightM,bool bLand=false)
	{
		const FVector Delta = (PointCm-Here)*.01;
		const FVector Wanted = FVector::VectorPlaneProject(Delta*.72-Speed*.25,Up).GetClampedToMaxSize(26.);
		const double Rise = bLand ? -9.4 : FMath::Clamp((Delta.Dot(Up)+HeightM)*.92-Speed.Dot(Up)*.23,-9.7,11.);
		const FVector Stick = Ship->GetActorQuat().UnrotateVector(Wanted+Up*Rise)/FMath::Max(1.,Ship->TopSpeedMps());
		Fly.Forward = Stick.X;
		Fly.Right = Stick.Y;
		Fly.Up = Stick.Z;
	};
	Run.EntryTime += DeltaSeconds;
	if (Map.Live)
	{
		Run.TraceDuration += DeltaSeconds;
		++Run.TraceFrames;
		const double Cost = Ship->SurveyScanMs();
		if (Cost>0.)
		{
			Run.TraceMs += Cost;
			Run.PeakTraceMs = FMath::Max(Run.PeakTraceMs,Cost);
			++Run.TraceCount;
		}
	}
	const auto ShoeCm = [this,Rig](int32 I) { return Planet->HeightAboveGroundM(Rig->SoleCm(I))*100.; };
	ASpaceShip::FGroundWash Flow;
	const bool bInfluence = Ship->GroundWash(Flow);
	if (Run.bCheckWash && bInfluence)
	{
		++Run.WashSamples;
		Run.bBadWash |= Ship->IsLanded() || Flow.Up.Dot(Up)<.999 || Flow.RadiusM<7.f || Flow.RadiusM>12.f
			|| Flow.WindMps.ContainsNaN() || Flow.Up.ContainsNaN();
		for (int32 i=0; i<4; ++i)
		{
			const FVector& Impact = Flow.JetsCm[i];
			const float Level = Flow.Strength[i];
			Run.bBadWash |= !FMath::IsFinite(Level) || Level<0.f || Level>1.f || Impact.ContainsNaN()
				|| FVector::DistSquared(Here,Impact)>6000.*6000.;
			Run.PeakBell = FMath::Max(Run.PeakBell,static_cast<double>(Level));
			Run.MaxFootprintError = FMath::Max(Run.MaxFootprintError,
				FMath::Abs((Impact-Flow.JetsCm[0]).Dot(Flow.Up)));
		}
	}
	switch (PhaseNumber)
	{
	case 1:
	{
		FlyTo(Run.RidgeOffsetCm,42.);
		// Initial placement jumps 13 km. Verify ground in the camera's
		// background as well as directly under the ship before taking the
		// first photo. A missing neighbour still fails after the timeout.
		if (Run.RidgeReadySec<0. && T>=Run.RidgeProbeSec && T>=2.57)
		{
			int32 Found=0;
			for (const FVector2D Offset : {FVector2D(0.,0.),FVector2D(-46.,74.),
				FVector2D(-137.,-27.),FVector2D(-116.,113.),FVector2D(-205.,63.)})
			{
				const FVector Point = Ship->FromShipM({Offset.X,Offset.Y,0.});
				const FVector Floor = Point-Planet->UpAt(Point)*(Planet->HeightAboveGroundM(Point)*100.);
				double DeltaCm=0.;
				int32 Level=INDEX_NONE;
				if (Planet->VisibleGround(Floor,DeltaCm,Level)) { ++Found; }
			}
			Run.RidgeProbeSec=T+.4;
			if (Found==5 || T>11.)
			{
				Run.RidgeReadySec=T;
				Run.Check(Found==5,FString::Printf(TEXT("ridge terrain visible under %d of 5 rays at %.2f s"),Found,T));
			}
		}
		const double Since=Run.RidgeReadySec<0. ? 0. : T-Run.RidgeReadySec;
		if (Since<2.7)
		{
			Outside({25.27,-18.6,13.67},{.6,0.,.4},59.f);
			if (Since>1.47) { Shot(TEXT("01_summit")); }
		}
		else { View(Ship,true); }
		if (Since>1.86 && TestNote==0)
		{
			FString Command;
			Run.Check(StatusScreen->ClickAtUV({.56,.052},&Command) && Command==TEXT("mfd_tab_4"),
				TEXT("STS selected on starboard display"));
			Fly.bGear = !Ship->IsGearGoingDown();
			++TestNote;
		}
		if (Since>3.73) { Shot(TEXT("02_approach")); }
		if (Ship->IsGearDown() && Since>5.43) { Next(); }
		break;
	}
	case 2:
		View(Ship,true);
		FlyTo(Run.RidgeOffsetCm,15.);
		if (T>2.34) { Shot(TEXT("03_rough")); }
		if (T>3.51) { Inspect(); }
		if (T>5.71) { Shot(TEXT("04_slope")); }
		if (Map.Live && Map.Site==Status::Slope && Map.SlopeDeg>9.) { Run.bSteep = true; }
		if (T>6.97)
		{
			Run.Check(Run.bSteep && Map.Blocked() && Map.SlopeDeg>9. && !Ship->IsLanded() && Gap>6. && Gap<19.,
				FString::Printf(TEXT("rejected %.2f deg slope at %.1f m"),Map.SlopeDeg,Gap));
			Next();
		}
		break;
	case 3:
		FlyTo(Run.RidgeOffsetCm,37.);
		Outside({16.8,20.95,-2.63},{1.75,0.,.42},63.f);
		if (!Map.Live && Speed.Dot(Up)>3.) { Run.bClearedRidge = true; }
		if (T>1.51) { Shot(TEXT("05_climb")); }
		if (T>4.34)
		{
			Run.Check(Run.bClearedRidge && Gap>29.,TEXT("positive climb, field overlay stowed"));
			Next();
		}
		break;
	case 4:
		FlyTo(Run.FieldCm,24.);
		if (!Ship->IsGearGoingDown() && Range<138. && TestNote==0) { Fly.bGear=true; ++TestNote; }
		if (Range>128.)
		{
			Outside({-19.7,-19.3,7.9},{.5,.0,.67},60.f);
			if (Range<184.) { Shot(TEXT("06_across")); }
		}
		else
		{
			View(Ship,true);
			if (Range<91.) { Shot(TEXT("07_shelf")); }
			if (Range<31.) { Inspect(); }
			if (Range<14.) { Shot(TEXT("08_drift")); }
		}
		if (Range<.36 && Speed.Size()<.31 && Ship->IsGearDown())
		{
			Run.Check(!Ship->IsLanded() && !Ship->IsAutoLanding(),TEXT("moved to another site without touchdown or automation"));
			Next();
		}
		break;
	case 5:
		FlyTo(Run.FieldCm,24.);
		View(Ship,true);
		if (T>1.)
		{
			Inspect();
			if (Map.Live && Map.Message==Status::Clear && Map.SlopeDeg>.6 && Range<.32) { Run.bLevel = true; }
		}
		if (T>2.14) { Shot(TEXT("09_clear")); }
		if (T>3.)
		{
			Run.Check(Run.bLevel && Map.Live && !Map.Blocked() && Range<.32,
				FString::Printf(TEXT("landing survey %.2f deg slope, toe %.2f m, range %.2f m"),Map.SlopeDeg,Map.ToeM,Range));
			Next();
		}
		break;
	case 6:
		if (Run.bCheckHover && T<3.44)
		{
			View(Ship,true);
			Fly.bBrake=true;
			const bool bMove=T>.42 && T<1.28;
			if (bMove) { Fly.Right=.42; }
			if (T>.94) { Shot(TEXT("09b_hover_trim")); }
			Run.WidestStepM=FMath::Max(Run.WidestStepM,Range);
			Run.bSawFineSlew|=Ship->Handling().Precision && Ship->Handling().HoverCommandMps.y>1.7
				&& FVector::DotProduct(Speed,Ship->GetActorRightVector())>1.4;
			if (T>1.59)
			{
				const FVector Trim = Ship->GetActorQuat().UnrotateVector(
					FVector::VectorPlaneProject((Run.FieldCm-Here)*.032,Up).GetClampedToMaxSize(3.9));
				const double Limit = FMath::Max(.01,Ship->Handling().HoverLimitMps);
				Fly.Forward=Trim.X/Limit;
				Fly.Right=Trim.Y/Limit;
			}
			break;
		}
		if (Run.bCheckHover && TestNote==0)
		{
			Run.Check(Run.bSawFineSlew && Run.WidestStepM>.82 && Run.WidestStepM<3.5 && Range<.32,
				FString::Printf(TEXT("assisted sidestep %.2f m and return, offset %.2f m"),Run.WidestStepM,Range));
			TestNote=1;
		}
		if (!Ship->IsLanded()) { FlyTo(Run.FieldCm,0.,true); }
		if (Run.bCheckHover && Gap<5.39 && !Ship->IsLanded())
		{
			Fly.bBrake=true;
			Fly.Forward=0.;
			Fly.Right=0.;
			Fly.Up=-1.;
			const auto Projection=Ship->HoverCue();
			if (Projection.Touchdown && Run.HoverArrival<0.)
			{
				Run.HoverArrival=T+Projection.Seconds;
				Run.HoverMarkCm=Here+Ship->GetActorForwardVector()*(Projection.OffsetM.x*100.)
					+Ship->GetActorRightVector()*(Projection.OffsetM.y*100.);
			}
		}
		if (Run.bCheckHover && Gap<5.39 && Gap>1.25 && !Ship->IsLanded())
		{
			View(Ship,true);
			if (Gap<4.34) { Shot(TEXT("10b_hover_descent")); }
			if (Run.HoverArrival>0.)
			{
				Inspect();
				if (T>Run.HoverArrival-3.83) { Shot(TEXT("10c_prediction")); }
			}
		}
		else if (Gap>(Run.bCheckHover ? 5.38 : 7.))
		{
			View(Ship,true);
			if (Gap<16.) { Shot(TEXT("10_vertical")); }
		}
		else
		{
			Outside({-.91,5.96,-.65},{-2.17,3.14,-.99},60.f);
			if (Gap<(Run.bCheckHover ? .84 : 3.) && !Ship->IsLanded()) { Shot(TEXT("11_foot")); }
		}
		Run.HighestStrokeM = FMath::Max(Run.HighestStrokeM,Ship->GearStrokeM());
		if (Ship->IsLanded())
		{
			if (Run.ClickedSec<0.)
			{
				Run.ClickedSec=T;
				if (Run.bCheckWash)
				{
					Run.Check(!Run.bBadWash && Run.WashSamples>=3 && Run.PeakBell>.03
						&& Run.MaxFootprintError<.001,FString::Printf(
						TEXT("four jet impacts: %d samples, peak %.3f, plane spread %.5fcm"),
						Run.WashSamples,Run.PeakBell,Run.MaxFootprintError));
					Run.Check(!bInfluence && Flow.RadiusM==0.f,TEXT("ground wake stops at weight on wheels"));
				}
				if (Run.bCheckHover)
				{
					const double Miss=FVector::VectorPlaneProject(Here-Run.HoverMarkCm,Up).Size()*.01;
					Run.Check(Run.HoverArrival>0. && Miss<.46 && FMath::Abs(T-Run.HoverArrival)<1.24,
						FString::Printf(TEXT("manual hover prediction missed by %.2fm and %.2fs"),Miss,T-Run.HoverArrival));
				}
			}
			if (T>Run.ClickedSec+.27) { Shot(TEXT("12_touch")); }
			if (T>Run.ClickedSec+1.41)
			{
				Run.WorstShoeCm = FMath::Max3(FMath::Abs(ShoeCm(0)),FMath::Abs(ShoeCm(1)),FMath::Abs(ShoeCm(2)));
				// Compare the visible mesh independently of the mathematical
				// collision surface, only once after suspension settles.
				double VisibleError = .0;
				int32 Seen = 0;
				for (int32 Foot=0; Foot<spaceflight::leg::Count; ++Foot)
				{
					int32 Level = INDEX_NONE;
					double HeightCm = 0.;
					if (Planet->VisibleGround(Rig->SoleCm(Foot),HeightCm,Level))
					{
						VisibleError = FMath::Max(VisibleError,FMath::Abs(HeightCm));
						++Seen;
					}
				}
				Run.Check(Ship->IsLanded() && Rig->Weighted()==3 && Run.WorstShoeCm<4.,
					FString::Printf(TEXT("three feet loaded on natural ground, max gap %.2f cm"),Run.WorstShoeCm));
				Run.Check(Seen==3 && VisibleError<7.,
					FString::Printf(TEXT("%d visible ground samples, max gap %.2f cm"),Seen,VisibleError));
				Run.Check(Range<1.6 && Run.HighestStrokeM>.003 && Run.HighestStrokeM<.136,
					FString::Printf(TEXT("on survey mark %.2f m, compression %.2f cm"),Range,Run.HighestStrokeM*100.));
				Fly.bRamp = !Ship->IsRampGoingOpen();
				Next();
			}
		}
		break;
	case 7:
		Outside({-16.59,5.71,.05},{-9.51,0.,.36},59.f);
		if (Ship->IsRampOpen() && T>3.87)
		{
			Shot(TEXT("13_access"));
			if (T>4.64 && !Picture)
			{
				using namespace spaceflight::leg;
				const double Angle = FMath::DegreesToRadians(Rig->RampDeg());
				const double X = RampToeM.x-RampHingeX;
				const FVector Toe(RampHingeX+X*FMath::Cos(Angle)-RampToeM.z*FMath::Sin(Angle),0.,
					X*FMath::Sin(Angle)+RampToeM.z*FMath::Cos(Angle));
				Run.LastToeCm = Planet->HeightAboveGroundM(Ship->FromShipM(Toe))*100.;
				Run.Check(FMath::Abs(Run.LastToeCm-RampLipM*100.)<3.6 && Ship->IsRampOpen(),
					FString::Printf(TEXT("ramp clears ground by %.2f cm"),Run.LastToeCm));
				Fly.bLeave = true;
				Next();
			}
		}
		break;
	case 8:
		if (Ship->HasPilot()) { View(Ship,false); }
		else
		{
			View(Walker,false);
			Walker->SetFirstPerson(true);
			Run.Check(Walker->IsAboard() && !Walker->IsSeatedInShip(),TEXT("pilot standing in cabin"));
			Next();
		}
		break;
	case 9:
	{
		const double Toe = Ship->RampFootM().X;
		if (Local.X>-6.)
		{
			View(Walker,false);
			if (Local.X<1.) { Shot(TEXT("14_outside")); }
		}
		else
		{
			Walker->SetFirstPerson(false);
			Outside({Toe-3.41,-3.12,.247},{Toe+1.35,0.,.11},62.f);
			if (Local.X<Toe+1.55) { Shot(TEXT("15_step")); }
		}
		const FVector Facing=Ship->GetActorQuat().UnrotateVector(Walker->LookDirection());
		const double Turn=FMath::FindDeltaAngleRadians(FMath::Atan2(Facing.Y,Facing.X),UE_DOUBLE_PI);
		Walk.YawRad=FMath::Clamp(Turn,-2.*DeltaSeconds,2.*DeltaSeconds);
		Walk.Right=FMath::Clamp(Local.Y*2.35,-.5,.5);
		if (FMath::Abs(Turn)<.21) { Walk.Forward=.67; }
		if (Local.X<Toe-2.94)
		{
			Walk = {};
			Run.Check(!Walker->IsAboard(),TEXT("walked from seat to hillside"));
			Next();
		}
		break;
	}
	case 10:
		Outside({-23.3,17.6,3.44},{-3.07,0.,.88},60.f);
		if (T>1.86) { Shot(TEXT("16_hillside")); }
		if (T>2.58)
		{
			Run.Check(Run.TraceCount>30 && Run.TraceFrames>0,
				FString::Printf(TEXT("%d surveys %.2f Hz, %.4f ms mean, %.3f ms peak, %.4f ms/frame"),
					Run.TraceCount,Run.TraceCount/FMath::Max(.01,Run.TraceDuration),Run.TraceMs/FMath::Max(1,Run.TraceCount),
					Run.PeakTraceMs,Run.TraceMs/FMath::Max(1,Run.TraceFrames)));
			Run.FieldLogs = Walker->SurveyCount();
			Next();
		}
		break;
	case 11:
	{
		if (TestNote==0)
		{
			Walker->SetFirstPerson(true);
			View(Walker,true);
			Walk.bToggleReceiver = !Walker->IsSurveying();
			++TestNote;
		}
		const FVector FootUp = Planet->UpAt(Walker->GetActorLocation());
		const double Pitch = FMath::Asin(FMath::Clamp(Walker->LookDirection().Dot(FootUp),-1.,1.));
		Walk.PitchRad = FMath::Clamp(-.386-Pitch,-2.34*DeltaSeconds,2.34*DeltaSeconds);
		Walk.bFire = Walker->IsSurveying() && T>.45 && T<1.98;
		if (T>1.2) { Shot(TEXT("17_sampling")); }
		if (T>2.2) { Shot(TEXT("18_logged")); }
		if (T>2.76)
		{
			Run.Check(Walker->IsSurveying() && Walker->SurveyCount()>Run.FieldLogs,
				FString::Printf(TEXT("field sample hand scanner %d, logs %d to %d at %.1f deg"),
					Walker->IsSurveying(),Run.FieldLogs,Walker->SurveyCount(),FMath::RadiansToDegrees(Pitch)));
			Run.Next(*Camera);
		}
		break;
	}
	}

	Ship->Script = Fly;
	Walker->Script = Walk;
	if (Picture || T>=Run.NextSample || TestPhase!=PhaseNumber)
	{
		auto Data = MakeShared<FJsonObject>();
		Data->SetNumberField(TEXT("phase"),PhaseNumber);
		Data->SetNumberField(TEXT("time_s"),Run.EntryTime);
		Data->SetNumberField(TEXT("frame_ms"),DeltaSeconds*1000.);
		Data->SetNumberField(TEXT("agl_m"),Gap);
		Data->SetNumberField(TEXT("range_m"),Range);
		Data->SetNumberField(TEXT("speed_mps"),Speed.Size());
		Data->SetNumberField(TEXT("climb_mps"),Speed.Dot(Up));
		Data->SetBoolField(TEXT("fine_hover"),Ship->Handling().Precision);
		Data->SetNumberField(TEXT("jet_radius_m"),Flow.RadiusM);
		if (bInfluence)
		{
			Data->SetNumberField(TEXT("wash_wind_mps"),Flow.WindMps.Size());
			for (int32 i=0; i<4; ++i)
			{
				const FVector Impact = Ship->ToShipM(Flow.JetsCm[i]);
				Data->SetNumberField(FString::Printf(TEXT("jet_%d_x_m"),i),Impact.X);
				Data->SetNumberField(FString::Printf(TEXT("jet_%d_y_m"),i),Impact.Y);
				Data->SetNumberField(FString::Printf(TEXT("jet_%d_strength"),i),Flow.Strength[i]);
			}
		}
		Data->SetNumberField(TEXT("slew_limit_mps"),Ship->Handling().HoverLimitMps);
		const auto Approach = Ship->HoverCue();
		Data->SetNumberField(TEXT("touchdown_s"),Approach.Touchdown ? Approach.Seconds : -1.);
		Data->SetNumberField(TEXT("touchdown_forward_m"),Approach.OffsetM.x);
		Data->SetNumberField(TEXT("touchdown_right_m"),Approach.OffsetM.y);
		Data->SetNumberField(TEXT("scan_ms"),Ship->SurveyScanMs());
		Data->SetBoolField(TEXT("survey"),Map.Live);
		Data->SetNumberField(TEXT("site"),static_cast<int32>(Map.Site));
		Data->SetNumberField(TEXT("message"),static_cast<int32>(Map.Message));
		Data->SetNumberField(TEXT("slope_deg"),Map.SlopeDeg);
		Data->SetNumberField(TEXT("drift_mps"),Map.DriftMps);
		Data->SetNumberField(TEXT("blocked"),Map.High);
		Data->SetNumberField(TEXT("static"),Map.Solid);
		Data->SetNumberField(TEXT("ramp_ground_m"),Map.ToeM);
		Data->SetNumberField(TEXT("living_cover_pressure"),CoverPressure());
		Data->SetNumberField(TEXT("living_cover_contacts"),CoverContacts());
		Data->SetBoolField(TEXT("landed"),Ship->IsLanded());
		Data->SetNumberField(TEXT("gear"),Ship->GearState());
		Data->SetNumberField(TEXT("ramp"),Ship->RampState());
		Data->SetNumberField(TEXT("weighted"),Rig->Weighted());
		Data->SetNumberField(TEXT("stroke_cm"),Ship->GearStrokeM()*100.);
		Data->SetNumberField(TEXT("nose_cm"),ShoeCm(0));
		Data->SetNumberField(TEXT("port_cm"),ShoeCm(1));
		Data->SetNumberField(TEXT("starboard_cm"),ShoeCm(2));
		Data->SetNumberField(TEXT("walker_x_m"),Local.X);
		Data->SetBoolField(TEXT("scanner"),Walker->IsSurveying());
		Data->SetNumberField(TEXT("field_logs"),Walker->SurveyCount());
		if (Picture)
		{
			Data->SetStringField(TEXT("image"),Picture);
			UE_LOG(LogRaiderAir,Display,TEXT("[raider-air] %s t %.1f h %.1f m range %.1f m slope %.2f deg contact %d"),
				Picture,Run.EntryTime,Gap,Range,Map.SlopeDeg,Rig->Weighted());
		}
		Run.Samples.Add(MakeShared<FJsonValueObject>(Data));
		Run.NextSample = TestPhase==PhaseNumber ? T+.137 : .0;
	}
}
