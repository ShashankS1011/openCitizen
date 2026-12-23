// Included after FRaiderAirRun. The ship ticks after the game mode.
// Sample the camera manager after both of them and before rendering.
// No survey camera, grass frustum hint, post-process or HUD overrides.
struct FSpaceMeadowFilm
{
	FDelegateHandle PostActors;
	bool bInserted=false, bOrbit=false, bStills=true;
	int32 PhotoCount() const { return bStills ? (bOrbit ? orbital_approach::Photos : meadow_approach::Photos) : 0; }
	int32 InitialCuts=0, Gate=0, Frames=0, BadCamera=0, BadCabin=0, BadPanels=0;
	int32 BadGear=0, GearFrames=0;
	double DeployM=-1., PreviousGear=0.;
	double Recovery=0., FlightTime=0., LastTime=-1., MinAGL=1.e6, MinFov=360., MaxFov=0., MaxSpeed=0.;
	double MaxEyeCm=0., LastAGL=0., LastPitch=0., StartWall=0., PreviousWall=0.;
	double NextGroundSample=0.;
	int32 MissingFloor=0, MissingAhead=0, AheadSamples=0;

	void Unbind()
	{
		if (PostActors.IsValid())
		{
			FWorldDelegates::OnWorldPostActorTick.Remove(PostActors);
			PostActors.Reset();
		}
	}
	~FSpaceMeadowFilm() { Unbind(); }

	void Insert(ASpaceShip& Craft, APlanetActor& Body)
	{
		if (bOrbit)
		{
			const auto Route=orbital_approach::Start(Body.Terrain());
			Craft.PlaceInFlight(&Body,Body.FromPlanetM(Route.Point),PlanetUnreal::Direction(Route.Nose),
				PlanetUnreal::Direction(planet::normalized(Route.Point)));
			bInserted=true;
			return;
		}
		const double Radius=Body.Terrain().radiusM();
		const auto Start=meadow_approach::Start(Radius);
		const auto Surface=Body.Terrain().sampleAt(Start);
		const FVector Up=PlanetUnreal::Direction(Start);
		const FVector Ahead=FVector::VectorPlaneProject(PlanetUnreal::Direction(meadow_approach::Course()),Up).GetSafeNormal();
		const FVector Nose=Ahead-Up*FMath::Tan(meadow_approach::AngleRad);
		const double Height=FMath::Max(Surface.heightM,Surface.waterHeightM)+meadow_approach::InsertionAGL;
		Craft.PlaceInFlight(&Body,Body.FromPlanetM(Start*(Radius+Height)),Nose,Up);
		bInserted=true;
	}

	void Fly(ASpaceShip& Craft, const APlanetActor& Body, double Dt)
	{
		const FVector Up=Body.UpAt(Craft.GetActorLocation());
		FlightTime+=spaceflight::MotionSeconds(Dt);
		const double Pitch=FMath::Asin(FMath::Clamp(Craft.GetActorForwardVector().Dot(Up),-1.,1.));
		const auto Input=bOrbit ? orbital_approach::Fly : meadow_approach::Fly;
		const auto Stick=Input(Craft.AltitudeM(),Pitch,Craft.TopSpeedMps(),Craft.Velocity().Dot(Up)*.01,Dt,Recovery);
		ASpaceShip::FCommands FlyInput;
		FlyInput.Forward=Stick.Throttle;
		FlyInput.Up=Stick.Lift;
		FlyInput.PitchRad=Stick.PitchRate*Dt;
		Craft.Script=FlyInput;
	}

	// Map the printed speed (PWR) and altitude (STS) to the actual viewport.
	// The lower panel edges normally extend beyond it. Only the glyph boxes
	// must fit. Their on-screen dimensions do not prove glyph contrast.
	static bool Readouts(const APlayerController& Controller, const ASpaceShip& Craft,
		int32 Width,int32 Height,FJsonObject& Data)
	{
		for (int32 Slot=0; Slot<2; ++Slot)
		{
			const auto* Panel=Craft.CockpitMfd(Slot);
			if (!IsValid(Panel) || !Panel->IsRegistered() || !Panel->IsPowered() || !Panel->HasLeasedRenderTarget()
				|| Panel->LogicalResolution()!=FIntPoint(1024,640)
				|| Panel->GetActiveMfdPage()!=(Slot ? ESpaceMfdPage::SelfStatus : ESpaceMfdPage::Power)) { return false; }
			const FVector2D Size=Panel->PhysicalSizeCm();
			// SpaceWyvernDisplay.inl, Velocity and Status. Native texture pixels.
			FBox2D Box(ForceInit);
			for (double X : {Slot ? 34. : 673.,Slot ? 182. : 805.})
			{
				for (double Y : {Slot ? 119. : 138.,Slot ? 146. : 179.})
				{
					FVector2D Pixel;
					const FVector AtCm=Panel->GetComponentTransform().TransformPosition({0.,(.5-X/1024.)*Size.X,(.5-Y/640.)*Size.Y});
					if (!Controller.ProjectWorldLocationToScreen(AtCm,Pixel,true) || Pixel.ContainsNaN()) { return false; }
					Box+=Pixel;
				}
			}
			auto Crop=MakeShared<FJsonObject>();
			Crop->SetNumberField(TEXT("left"),Box.Min.X);
			Crop->SetNumberField(TEXT("top"),Box.Min.Y);
			Crop->SetNumberField(TEXT("right"),Box.Max.X);
			Crop->SetNumberField(TEXT("bottom"),Box.Max.Y);
			Data.SetObjectField(Slot ? TEXT("altitude_px") : TEXT("speed_px"),Crop);
			if (Box.Min.X<0. || Box.Min.Y<0. || Box.Max.X>=Width || Box.Max.Y>=Height || Box.GetSize().Y<8.) { return false; }
		}
		return true;
	}

	void Observe(FRaiderAirRun& Run,APlayerController& Controller,const ASpaceShip& Craft,
		const ASpaceCharacter& Walker,const APlanetActor& Body,float Dt)
	{
		const double T=Run.Timer;
		if (T<=0. || T<=LastTime) { return; }
		LastTime=T;
		// Engine DeltaSeconds is bounded. Preserve actual waiting time and
		// the game clock separately, including frames with no movie readback.
		const double Wall=FPlatformTime::Seconds()-StartWall;
		const double WallStep=Wall-PreviousWall;
		PreviousWall=Wall;
		if (!Controller.PlayerCameraManager) { ++BadCamera; return; }
		const auto* Eye=Craft.FindComponentByClass<UCameraComponent>();
		const FMinimalViewInfo& View=Controller.PlayerCameraManager->GetCameraCacheView();
		const FVector Forward=View.Rotation.Vector();
		const FVector Up=View.Rotation.Quaternion().GetUpVector();
		const FVector Radial=Body.UpAt(View.Location);
		const double AGL=Body.HeightAboveGroundM(View.Location);
		const double ViewPitch=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Radial.Dot(Forward),-1.,1.)));
		const double ErrorCm=Eye ? FVector::Dist(View.Location,Eye->GetComponentLocation()) : 1.e6;
		const bool bHUD=Controller.GetHUD() && Controller.GetHUD()->bShowHUD;
		const bool bSeated=Controller.GetPawn()==&Craft && Controller.GetViewTarget()==&Craft && bHUD
			&& Walker.IsSeatedInShip() && Walker.GetAttachParentActor()==&Craft
			&& Craft.HasPilot() && !Craft.IsSeatTransitioning() && !Craft.IsThirdPersonCamera() && Craft.ShipViewBlendAlpha()<.001f
			&& Craft.IsInCabin(View.Location) && !Craft.IsLanded() && Craft.IsRampShut();
		// TickParts can extend the gear at the end of the orbital swoop.
		// Verify this independently. A late approach must never hide a bad
		// camera, pilot, ramp or HUD sample. The shorter flight stays clean.
		if (bOrbit)
		{
			const double Gear=Craft.GearState();
			const bool bDemand=Craft.IsGearGoingDown();
			if (bDemand && GearFrames==0) { DeployM=Craft.AltitudeM(); }
			const bool bNearGround=Gate==orbital_approach::Photos && Craft.bAutoGear &&
				Craft.AltitudeM()<35. && Craft.SpeedMps()<42.;
			if (!FMath::IsFinite(Gear) || Gear<0. || Gear>1. ||
				(bDemand && (!bNearGround || Gear+1.e-6<PreviousGear)) ||
				(!bDemand && (!Craft.IsGearUp() || GearFrames>0)))
			{
				++BadGear;
			}
			GearFrames+=bDemand ? 1 : 0;
			PreviousGear=Gear;
		}
		const bool bEye=Eye && ErrorCm<1. && FMath::Abs(Eye->FieldOfView-View.FOV)<.1f
			&& Eye->GetComponentQuat().AngularDistance(View.Rotation.Quaternion())<.003
			&& FVector::Dist(Craft.ToShipM(View.Location),Craft.CockpitEyeLocalM())<.25
			&& FMath::Abs(Controller.GetWorld()->GetTimeSeconds()-Controller.PlayerCameraManager->GetCameraCacheTime())<.001;
		MaxEyeCm=FMath::Max(MaxEyeCm,ErrorCm);
		MinFov=FMath::Min(MinFov,double(View.FOV));
		MaxFov=FMath::Max(MaxFov,double(View.FOV));
		MaxSpeed=FMath::Max(MaxSpeed,Craft.SpeedMps());
		MinAGL=FMath::Min(MinAGL,AGL);
		LastAGL=AGL;
		LastPitch=ViewPitch;
		++Frames;
		if (!bSeated || (!bOrbit && !Craft.IsGearUp())) { ++BadCabin; }
		if (!bEye) { ++BadCamera; }

		int32 ClipFrame=INDEX_NONE;
		SpaceReview::Tick(2,T,Run.Directory,&ClipFrame);
		const bool bGate=(bOrbit ? (Gate<orbital_approach::Photos && AGL<=orbital_approach::ShotsM[Gate])
			: meadow_approach::AtGate(Gate,AGL,FlightTime,Recovery)) && !FScreenshotRequest::IsScreenshotRequested();
		int32 Width=0,Height=0;
		Controller.GetViewportSize(Width,Height);
		auto Row=MakeShared<FJsonObject>();
		Row->SetNumberField(TEXT("time_s"),T);
		Row->SetNumberField(TEXT("wall_s"),Wall);
		Row->SetNumberField(TEXT("wall_ms"),WallStep*1000.);
		Row->SetNumberField(TEXT("flight_tick"),Frames);
		Row->SetNumberField(TEXT("flight_s"),FlightTime);
		Row->SetNumberField(TEXT("frame_ms"),1000.*Dt);
		Row->SetNumberField(TEXT("clip_frame"),ClipFrame);
		Row->SetNumberField(TEXT("width"),Width);
		Row->SetNumberField(TEXT("height"),Height);
		Row->SetNumberField(TEXT("fov_deg"),View.FOV);
		Row->SetNumberField(TEXT("pitch_deg"),ViewPitch);
		Row->SetNumberField(TEXT("camera_agl_m"),AGL);
		Row->SetNumberField(TEXT("ship_agl_m"),Craft.AltitudeM());
		Row->SetNumberField(TEXT("speed_mps"),Craft.SpeedMps());
		Row->SetNumberField(TEXT("climb_mps"),Craft.Velocity().Dot(Radial)*.01);
		Row->SetNumberField(TEXT("eye_error_cm"),ErrorCm);
		Row->SetBoolField(TEXT("pilot"),bSeated && bEye);
		const auto Vec=[&Row](const TCHAR* Key,const planet::Vec3d& V)
		{
			Row->SetArrayField(Key,{MakeShared<FJsonValueNumber>(V.x),MakeShared<FJsonValueNumber>(V.y),MakeShared<FJsonValueNumber>(V.z)});
		};
		Vec(TEXT("eye_planet_m"),Body.ToPlanetM(View.Location));
		Vec(TEXT("forward"),PlanetUnreal::ToPlanetPosition(Forward*100.));
		Vec(TEXT("up"),PlanetUnreal::ToPlanetPosition(Up*100.));
		if (!Readouts(Controller,Craft,Width,Height,*Row)) { ++BadPanels; }
		const FVector Right=View.Rotation.Quaternion().GetRightVector();
		FVector2D Pixel;
		double VerticalRadians=0.;
		if (Controller.ProjectWorldLocationToScreen(View.Location+Forward*200.+Right*100.,Pixel,true)
			&& Width>0 && Height>0 && Pixel.X>.5*Width)
		{
			const double FocalPx=2.*Pixel.X-Width;
			Row->SetNumberField(TEXT("horizontal_deg"),2.*FMath::RadiansToDegrees(FMath::Atan(.5*Width/FocalPx)));
			VerticalRadians=2.*FMath::Atan(.5*Height/FocalPx);
			Row->SetNumberField(TEXT("vertical_deg"),FMath::RadiansToDegrees(VerticalRadians));
		}
		else { ++BadCamera; }

		if (bOrbit)
		{
			Row->SetNumberField(TEXT("sea_level_m"),planet::length(Body.ToPlanetM(View.Location))-Body.Terrain().radiusM());
			Row->SetBoolField(TEXT("settled"),Body.IsSettled());
			Row->SetBoolField(TEXT("seated"),bSeated);
			Row->SetBoolField(TEXT("hud"),bHUD);
			Row->SetBoolField(TEXT("gear_requested"),Craft.IsGearGoingDown());
			Row->SetBoolField(TEXT("auto_gear"),Craft.bAutoGear);
			Row->SetNumberField(TEXT("gear"),Craft.GearState());
		}
		// Probe only the continuous, powered leg. The selected mesh, ground
		// under the hull, and the surface visible ahead can be very different.
		static const bool bMeasure=FParse::Param(FCommandLine::Get(),TEXT("TraceFlightGround"));
		static const bool bTextures=FParse::Param(FCommandLine::Get(),TEXT("ReviewTextureData"));
		if (bMeasure)
		{
			const auto Here=Body.ToPlanetM(View.Location);
			const int32 Depth=Body.TerrainDepthAt(Here);
			MissingFloor+=int32(Depth==INDEX_NONE);
			Row->SetNumberField(TEXT("ground_level"),Depth);
			Row->SetNumberField(TEXT("ground_target"),Body.RequestedTerrainDepth(Here,AGL));
			Row->SetNumberField(TEXT("trees"),Body.NumTrees());
			Row->SetNumberField(TEXT("cover"),Body.NumCover());
			if (AGL<3200. && (bGate || Wall>=NextGroundSample))
			{
				NextGroundSample=Wall+.1;
				const auto Ray=meadow_approach::Sight(PlanetUnreal::ToPlanetPosition(Forward*100.),
					PlanetUnreal::ToPlanetPosition(Up*100.),VerticalRadians);
				const double Slant=meadow_approach::TerrainRange(Body.Terrain(),Here,Ray);
				if (Slant>0.)
				{
					const auto Point=Here+Ray*Slant;
					const auto* Surface=Body.VisibleSurfaceMaterial(Body.FromPlanetM(Point));
					++AheadSamples;
					MissingAhead+=int32(!Surface);
					Row->SetNumberField(TEXT("ahead_m"),Slant);
					Row->SetNumberField(TEXT("ahead_level"),Body.TerrainDepthAt(Point));
					Row->SetStringField(TEXT("ahead_material"),Surface ? GetNameSafe(Surface->GetMaterial()) : TEXT("none"));
					if (Surface && bTextures && bGate)
					{
						SpaceTextureReview::Capture(Gate+1,Run.Directory/TEXT("ground"),Surface);
					}
				}
			}
		}
		if (bGate && bOrbit)
		{
			const double Target=orbital_approach::ShotsM[Gate];
			const FString File=FString::Printf(TEXT("%02d_%dm.png"),Gate+1,int32(Target));
			Row->SetNumberField(TEXT("gate_m"),Target);
			Run.Check(AGL>Target-FMath::Max(10.,.08*Target) && ViewPitch< -13. && Craft.SpeedMps()>16.,
				FString::Printf(TEXT("%s t %.3f wall %.3f eye %.1f m, %.1f m/s, pitch %.2f, settled %d"),
					*File,T,Wall,AGL,Craft.SpeedMps(),ViewPitch,Body.IsSettled()));
			if (bStills)
			{
				Row->SetStringField(TEXT("image"),File);
				Run.Images.Add(File);
				FScreenshotRequest::RequestScreenshot(Run.Directory/File,false,false);
				SpaceReview::CollectStill();
			}
			++Gate;
		}
		else if (bGate)
		{
			static const TCHAR* Names[]={TEXT("01_1000m.png"),TEXT("02_400m.png"),TEXT("03_100m.png"),
				TEXT("04_65m.png"),TEXT("05_grass.png"),TEXT("06_level.png")};
			static_assert(UE_ARRAY_COUNT(Names)==meadow_approach::Photos);
			const FString File=Names[Gate];
			const bool bLevel=Gate==meadow_approach::DescentShots;
			const double Target=bLevel ? 39. : meadow_approach::GateM[Gate];
			const auto EyeM=Body.ToPlanetM(View.Location);
			const auto Ray=meadow_approach::Sight(PlanetUnreal::ToPlanetPosition(Forward*100.),PlanetUnreal::ToPlanetPosition(Up*100.),VerticalRadians);
			const double Range=meadow_approach::TerrainRange(Body.Terrain(),EyeM,Ray);
			const auto* Ground=Range>0. ? Body.VisibleSurfaceMaterial(Body.FromPlanetM(EyeM+Ray*Range)) : nullptr;
			Row->SetNumberField(TEXT("terrain_slant_m"),Range);
			const FString Surface=Ground ? GetNameSafe(Ground->GetMaterial()) : TEXT("none");
			Row->SetStringField(TEXT("surface"),Surface);
			Row->SetStringField(TEXT("image"),File);
			Row->SetNumberField(TEXT("gate_m"),Target);
			Run.Check(Ground && (Gate!=4 || Range<100.) && Craft.SpeedMps()>22. && (bLevel ? FMath::Abs(ViewPitch+4.5)<4. && FMath::Abs(AGL-Target)<17.
				: FMath::Abs(AGL-Target)<8. && ViewPitch< -18.),
				FString::Printf(TEXT("%s t %.2f eye %.2f m, ship %.2f m, %.1f m/s, slant %.1f m, FOV %.2f, pitch %.2f, %s"),
					*File,T,AGL,Craft.AltitudeM(),Craft.SpeedMps(),Range,View.FOV,ViewPitch,*Surface));
			Run.Images.Add(File);
			FScreenshotRequest::RequestScreenshot(Run.Directory/File,false,false);
			SpaceReview::CollectStill();
			++Gate;
		}
		Run.Samples.Add(MakeShared<FJsonValueObject>(Row));
	}

	void Complete(FRaiderAirRun& Run)
	{
		if (FParse::Param(FCommandLine::Get(),TEXT("TraceFlightGround")))
		{
			Run.Check(MissingFloor==0 && AheadSamples>0 && MissingAhead==0,
				FString::Printf(TEXT("powered approach missing ground in %d of %d frames, %d of %d windshield samples"),
					MissingFloor,Frames,MissingAhead,AheadSamples));
		}
		Unbind();
		Run.Check(Frames>90 && BadCabin==0 && BadCamera==0 && Run.CameraCuts==InitialCuts && LastTime>35.
			&& (bOrbit ? Recovery>=4.2 : FlightTime>=meadow_approach::Duration),
			FString::Printf(TEXT("%d post-camera ticks, %d bad seats/HUD, %d stale eyes (peak %.2f cm), %d cuts"),
				Frames,BadCabin,BadCamera,MaxEyeCm,Run.CameraCuts-InitialCuts));
		if (bOrbit)
		{
			Run.Check(BadGear==0 && (GearFrames==0 || PreviousGear>.001),
				FString::Printf(TEXT("%d unexpected gear states, %d descent assist frames, onset %.2f m, extension %.3f"),
					BadGear,GearFrames,DeployM,PreviousGear));
		}
		Run.Check(BadPanels==0 && MinFov>=89.5 && MaxFov<=93.5 && MaxFov-MinFov>.2,
			FString::Printf(TEXT("%d clipped/unpowered readouts, lens %.2f to %.2f deg"),BadPanels,MinFov,MaxFov));
		Run.Check(Gate==(bOrbit ? orbital_approach::Photos : meadow_approach::Photos) && MinAGL>20. && LastAGL<65. && MaxSpeed>(bOrbit ? 1400. : 80.)
			&& FMath::Abs(LastPitch+4.5)<4.,
			FString::Printf(TEXT("cleared %.2f m and recovered at %.2f m pitch %+.2f, peak %.2f m/s"),
				MinAGL,LastAGL,LastPitch,MaxSpeed));
	}
};
