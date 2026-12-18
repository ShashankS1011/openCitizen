		// This adds no surrogate camera to the interaction. The only
		// observer shot after entry is under the console at both pedals.
		namespace Key = wyvern::helm;
		auto& Fit=Run.Transfer;
		const auto& Motion=Transfer->Motion;
		const auto& Axes=Transfer->Inputs;
		const auto InSight=[&ChairView,Cockpit](const FVector& InShipCm)
		{
			const FVector Local=ChairView.InverseTransformPosition(InShipCm);
			const double Half=Local.X*FMath::Tan(FMath::DegreesToRadians(.5*Cockpit->FieldOfView));
			return Local.X>2. && FMath::Abs(Local.Y)<Half && FMath::Abs(Local.Z)<Half*.5625;
		};
		const auto AimAt=[&](const FVector2D& Goal)
		{
			Fly.bLook=true;
			Fly.Look=Goal-Run.Aim;
			Run.Aim=Goal;
		};
		const auto CentreCm=[this](int32 Index)
		{
			const auto Q=Key::ContactCm(Index);
			const auto* Panel=Ship->CockpitMfd(Key::Display(Index));
			return Panel->GetRelativeTransform().TransformPosition(FVector(Q.x,Q.y,Q.z));
		};
		const auto Focus=[&](int32 Index)
		{
			const auto Angle=(CentreCm(Index)-Ship->CockpitEyeLocalM()*100.).Rotation();
			return FVector2D(FMath::DegreesToRadians(Angle.Yaw),FMath::DegreesToRadians(Angle.Pitch));
		};

		Point->SetNumberField(TEXT("pitch_control"),Axes.Pitch.Position);
		Point->SetNumberField(TEXT("bank_control"),Axes.Bank.Position);
		Point->SetNumberField(TEXT("pedal_control"),Axes.Yaw.Position);
		Point->SetNumberField(TEXT("footlight_lm"),Transfer->PedalLumens());
		Point->SetNumberField(TEXT("release_lm"),Transfer->ReleaseLumens());
		const auto Neck=Bone(TEXT("neck_01"));
		const auto LocalNeck=ChairView.InverseTransformPosition(Neck);
		const double HalfFov=FMath::DegreesToRadians(.5*Cockpit->FieldOfView);
		const double HalfVertical=FMath::Atan(FMath::Tan(HalfFov)*.5625);
		const double CollarEdge=FMath::Max(
			FMath::Abs(LocalNeck.Y)*FMath::Cos(HalfFov)-LocalNeck.X*FMath::Sin(HalfFov),
			FMath::Abs(LocalNeck.Z)*FMath::Cos(HalfVertical)-LocalNeck.X*FMath::Sin(HalfVertical));
		Point->SetStringField(TEXT("neck_cm"),Neck.ToString());
		Point->SetNumberField(TEXT("neck_beyond_frame_cm"),CollarEdge);
		Point->SetNumberField(TEXT("glance"),Ship->PilotGlance());
		Point->SetNumberField(TEXT("seat_s"),Motion.Time);
		Point->SetNumberField(TEXT("pilot_yaw_deg"),Transfer->OperatorPose.Facing);
		Point->SetNumberField(TEXT("focused"),Ship->FocusedCockpitSwitch());
		Point->SetNumberField(TEXT("cabin"),Ship->CabinLightMode());
		Point->SetNumberField(TEXT("gap_m"),Ship->LandingGapM());
		Point->SetBoolField(TEXT("ramp_locked"),Ship->IsRampShut());
		for (int32 I=0; I<2; ++I)
		{
			const bool bRight=I==1;
			const FString Side=bRight ? TEXT("right_") : TEXT("left_");
			const auto& Arm=bRight ? Right : Left;
			const auto& Touch=Transfer->Hands[I];
			const auto* Release=Transfer->Paddle(I);
			const auto* Board=Transfer->Pedal(I);
			const double Sign=bRight ? 1. : -1.;
			// Measure a patch on the actual suit in the distal index
			// frame, independent of the actor IK target or switch state.
			const auto Tip=Bone(bRight ? TEXT("index_03_r") : TEXT("index_03_l"));
			const auto Joint=Bone(bRight ? TEXT("index_02_r") : TEXT("index_02_l"));
			const auto Index=Bone(bRight ? TEXT("index_01_r") : TEXT("index_01_l"));
			const auto Pinky=Bone(bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
			const auto Basis=FRotationMatrix::MakeFromXY(Tip-Joint,(Pinky-Index)*Sign).ToQuat();
			const auto Patch=Tip+Basis.RotateVector(bRight ? FVector(2.134,.226,-.834) : FVector(2.146,-.24,-.806));
			const auto Local=Release->GetComponentTransform().InverseTransformPosition(Ship->FromShipM(Patch*.01));
			const auto& Pad=Motion.Arm[I];
			const auto ReadBoot=[&](const FName Name)
			{
				return Board->GetComponentTransform().InverseTransformPosition(PilotMesh->GetSocketLocation(Name));
			};
			const auto Heel=ReadBoot(bRight ? TEXT("foot_r") : TEXT("foot_l"));
			const auto Ball=ReadBoot(bRight ? TEXT("ball_r") : TEXT("ball_l"));
			const auto Shoulder=Bone(bRight ? TEXT("upperarm_r") : TEXT("upperarm_l"));
			const auto Elbow=Bone(bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
			const auto Knee=Bone(bRight ? TEXT("calf_r") : TEXT("calf_l"));
			const auto SightGap=[&](const FVector& BoneCm)
			{
				return FMath::PointDistToSegment(BoneCm,ChairView.GetLocation(),Patch);
			};
			const double ArmGap=FMath::Min3(SightGap(Shoulder),SightGap(Elbow),SightGap((Shoulder+Elbow)*.5));
			const double Depth=Ball.Z+7.144;
			const bool bVisible=InSight(Patch);
			// This observer runs before the ship. The current skeletal
			// pose reflects the *previous* ship tick's simulation period.
			const double Step=(!Fit.LastWristCm[I].IsZero() && Fit.LastSampleS>.006)
				? .01*FVector::Dist(Fit.LastWristCm[I],Arm.Wrist)/Fit.LastSampleS : 0.;
			Fit.LastWristCm[I]=Arm.Wrist;
			Point->SetNumberField(Side+TEXT("grip"),Pad.Close);
			Point->SetStringField(Side+TEXT("shoulder_cm"),Shoulder.ToString());
			Point->SetStringField(Side+TEXT("elbow_cm"),Elbow.ToString());
			Point->SetStringField(Side+TEXT("knee_cm"),Knee.ToString());
			Point->SetNumberField(Side+TEXT("upper_arm_to_index_ray_cm"),ArmGap);
			Point->SetNumberField(Side+TEXT("pressure"),Pad.Touch);
			Point->SetNumberField(Side+TEXT("release_lamp"),Transfer->LampLevel(I));
			Point->SetStringField(Side+TEXT("index_on_key_cm"),Local.ToString());
			Point->SetBoolField(Side+TEXT("index_in_view"),bVisible);
			Point->SetNumberField(Side+TEXT("pad_depth_cm"),Local.Z);
			Point->SetNumberField(Side+TEXT("applied"),Touch.Applied);
			Point->SetNumberField(Side+TEXT("aborted"),Touch.Aborted);
			Point->SetNumberField(Side+TEXT("active_key"),Touch.Active.Key);
			Point->SetNumberField(Side+TEXT("queued_key"),Touch.Waiting.Key);
			Point->SetNumberField(Side+TEXT("palm_mps"),Step);
			Point->SetStringField(Side+TEXT("ankle_on_board_cm"),Heel.ToString());
			Point->SetNumberField(Side+TEXT("ball_depth_cm"),Depth);
			const FVector2D Surface(Local.X,Local.Y);
			if (bMotion && Pad.Touch>.99 && Pad.Brace>.99 && P.Yaw>24. && P.Yaw<151.)
			{
				++Fit.GripFrames[I];
				if (bVisible && PC->GetViewTarget()==Ship) { ++Fit.VisibleFrames[I]; }
				Fit.SignedDepthCm[I]+=Local.Z;
				Fit.DepthPeakCm[I]=FMath::Max(Fit.DepthPeakCm[I],FMath::Abs(Local.Z));
				Fit.AcrossPeakCm[I]=FMath::Max(Fit.AcrossPeakCm[I],Surface.Size());
				const double Error=FMath::Abs(Release->GetRelativeLocation().Z
					-(wyvern::transfer::SwitchUpCm-wyvern::transfer::SwitchTravelCm*Pad.Touch));
				Fit.PadPeakCm=FMath::Max(Fit.PadPeakCm,Error);
			}
			if (PhaseNumber>=8)
			{
				++Fit.HeelFrames;
				Fit.AnkleCm=FMath::Max(Fit.AnkleCm,Heel.Size());
				Fit.BallCm=FMath::Max(Fit.BallCm,FMath::Abs(Depth));
				Fit.PalmPeakMps=FMath::Max(Fit.PalmPeakMps,Step);
				if (PhaseNumber==8) { Fit.ThumbsCm=FMath::Max(Fit.ThumbsCm,Arm.ThumbError()); }
				if (Touch.Active.Key!=INDEX_NONE)
				{
					const double Miss=FVector::Dist(CentreCm(Touch.Active.Key),Arm.IndexTip);
					Fit.MinTipCm[I]=FMath::Min(Fit.MinTipCm[I],Miss);
					Point->SetNumberField(Side+TEXT("switch_error_cm"),Miss);
				}
			}
		}

		Fit.LastSampleS=DeltaSeconds;
		if (PhaseNumber==3 && T>1.03)
		{
			// Click the cabin selector and stand before the contacts close.
			AimAt(Focus(Key::Cabin)*FMath::SmoothStep(1.03,1.48,T));
			if (T>1.73 && Fit.TimedSec<0.)
			{
				Run.Check(Ship->FocusedCockpitSwitch()==Key::Cabin,TEXT("cabin selector under the cursor before release"));
				Fly.bPanelClick=true;
				Fit.TimedSec=T;
			}
			if (Fit.TimedSec>=0. && T-Fit.TimedSec>.063)
			{
				Fit.bCancelStarted=Transfer->Hands[1].Active.Key==Key::Cabin;
				Run.Check(Fit.bCancelStarted && Ship->CabinLightMode()==1,TEXT("selector armed while reaching, lighting unchanged"));
				Run.LastSeatFovDeg=Cockpit->FieldOfView;
				Fly.bLeave=true;
				Next();
			}
		}
		else if (PhaseNumber==4 && !Ship->HasPilot())
		{
			Run.Check(Fit.bCancelStarted && Ship->CabinLightMode()==1 && Transfer->Hands[1].Aborted==1
				&& Transfer->Hands[1].Applied==0 && !Transfer->Hands[1].Busy(),TEXT("leaving cancels the pending cabin command"));
		}
		else if (PhaseNumber==7)
		{
			if (Travel>.353) { Shot(TEXT("16_press")); }
			if (Travel>.667) { Shot(TEXT("17_both_rails")); }
			if (Travel>.792) { Shot(TEXT("18_quadrant")); }
			if (Travel>.868) { Shot(TEXT("19_grasp")); }
			if (TestPhase==8)
			{
				for (int32 I=0; I<2; ++I)
				{
					const double Depth=Fit.SignedDepthCm[I]/FMath::Max(1,Fit.GripFrames[I]);
					Run.Check(Transfer->LatchCount(I)==3 && Transfer->LampLevel(I)==0 && Fit.GripFrames[I]>=14
						&& FMath::Abs(Depth)<1.1 && Fit.DepthPeakCm[I]<2.5 && Fit.AcrossPeakCm[I]<5.8,
						FString::Printf(TEXT("arm %d latch %d held %d frames signed %.2f cm peak %.2f radius %.2f"),
							I,Transfer->LatchCount(I),Fit.GripFrames[I],Depth,Fit.DepthPeakCm[I],Fit.AcrossPeakCm[I]));
					Run.Check(Fit.VisibleFrames[I]>=4,FString::Printf(TEXT("arm %d release visible in first person %d held frames"),
						I,Fit.VisibleFrames[I]));
				}
				Run.Check(Fit.PadPeakCm<.025,FString::Printf(TEXT("release travel error %.2f mm"),10.*Fit.PadPeakCm));
			}
		}

		else if (PhaseNumber==8)
		{
			const double Yaw=.767*FMath::SmoothStep(.86,1.54,T)-1.586*FMath::SmoothStep(1.88,2.79,T);
			AimAt(FVector2D(Yaw,-1.383*FMath::SmoothStep(.01,.636,T)));
			Fit.Down=FMath::Max(Fit.Down,Ship->PilotGlance());
			if (T>.799) { Shot(TEXT("20_both_controls")); }
			if (T>1.69) { Shot(TEXT("21_column")); }
			if (T>2.92) { Shot(TEXT("22_throttle")); }
			if (T>3.32)
			{
				Run.Check(Fit.Down>.99 && !Ship->IsInspectingDash(),TEXT("deep glance clears the display cursor"));
				Run.Check(Fit.ThumbsCm<2.2,FString::Printf(TEXT("glove to thumb keys %.2f cm"),Fit.ThumbsCm));
				Fit.TimedSec=-1.;
				Next();
			}
		}
		else if (PhaseNumber==9)
		{
			// Keep looking at the controls. The ordinary ray pick, stroke
			// and carrier commands perform every change here.
			const auto RampAim=Focus(Key::Ramp);
			const auto CabinAim=Focus(Key::Cabin);
			const auto StartAim=Focus(Key::Start);
			if (T<1.39) { AimAt(FMath::Lerp(FVector2D(-.819,-1.383),RampAim,FMath::SmoothStep(0.,.63,T))); }
			else if (T<3.87) { AimAt(FMath::Lerp(RampAim,CabinAim,FMath::SmoothStep(1.39,1.83,T))); }
			else if (T<5.49) { AimAt(FMath::Lerp(CabinAim,StartAim,FMath::SmoothStep(3.87,4.43,T))); }
			constexpr double Times[]={.766,2.02,2.132,3.221,4.621};
			constexpr int32 Keys[]={Key::Ramp,Key::Cabin,Key::Cabin,Key::Cabin,Key::Start};
			if (Fit.Clicks<static_cast<int32>(UE_ARRAY_COUNT(Times)) && T>=Times[Fit.Clicks])
			{
				const int32 Want=Keys[Fit.Clicks];
				Run.Check(Ship->FocusedCockpitSwitch()==Want,
					FString::Printf(TEXT("tap %d selected %d, hovered %d"),Fit.Clicks,Want,Ship->FocusedCockpitSwitch()));
				Fly.bPanelClick=true;
				Fit.TimedSec=T;
				++Fit.Clicks;
			}
			if (Fit.Clicks==1 && Fit.ClickDelayS<=0. && !Ship->IsRampGoingOpen())
			{
				Fit.ClickDelayS=T-Fit.TimedSec;
			}
			const auto& Starboard=Transfer->Hands[1];
			if (Starboard.Waiting.Key==Key::Cabin)
			{
				Fit.bQueued=true;
				Fit.bStayedWhite|=Ship->CabinLightMode()==1 && Starboard.Applied==1;
			}
			Fit.bSawRed|=Ship->CabinLightMode()==2 && Starboard.Applied==2;
			Fit.bSawDark|=Ship->CabinLightMode()==0 && Starboard.Applied==3;
			Fit.bSawWhite|=Ship->CabinLightMode()==1 && Starboard.Applied==4;
			if (T>1.044) { Shot(TEXT("23_ramp")); }
			if (T>2.312) { Shot(TEXT("24_red")); }
			if (T>2.745) { Shot(TEXT("25_dark")); }
			if (T>3.548) { Shot(TEXT("26_restore")); }
			if (T>4.936) { Shot(TEXT("27_start")); }
			if (T>5.385) { Shot(TEXT("28_return")); }
			if (T>5.99 && (Ship->IsRampShut() || T>10.55))
			{
				Run.Check(Fit.ClickDelayS>.214 && Fit.ClickDelayS<.459 && Ship->IsRampShut(),
					FString::Printf(TEXT("mechanical ramp command %.3fs after click, lock %d"),
						Fit.ClickDelayS,Ship->IsRampShut()));
				Run.Check(Fit.bQueued && Fit.bStayedWhite && Fit.bSawRed && Fit.bSawDark && Fit.bSawWhite,
					FString::Printf(TEXT("same hand retap %d, pending %d, lighting sequence %d/%d/%d"),
						Fit.bQueued,Fit.bStayedWhite,Fit.bSawRed,Fit.bSawDark,Fit.bSawWhite));
				Run.Check(Starboard.Applied==4 && Transfer->Hands[0].Applied==1 && !Starboard.Busy() && !Transfer->Hands[0].Busy(),
					FString::Printf(TEXT("one action per accepted tap L %d R %d"),Transfer->Hands[0].Applied,Starboard.Applied));
				Run.Check(Fit.MinTipCm[0]<2.8 && Fit.MinTipCm[1]<2.8,
					FString::Printf(TEXT("contact on both panels L %.2f R %.2f cm"),Fit.MinTipCm[0],Fit.MinTipCm[1]));
				Run.Check(Ship->PilotGlance()<.01 && Left.Error()<2. && Right.Error()<2.,TEXT("hands returned to live controls"));
				Run.Aim=FVector2D::ZeroVector;
				Next();
			}
		}
		else if (PhaseNumber==10)
		{
			// Lift on normal pilot commands, then make two short turns
			// over the pad. The shoe on the inside pushes forward.
			Fly.Up=T<3.42 ? 1. : 0.;
			Fly.Forward=T<.88 ? 0. : .88;
			Fly.bBurn=T>3.54 && T<4.54;
			const double Rudder=T<1.81 ? 0. : T<2.966 ? .63 : T<4.136 ? -.67 : 0.;
			Fly.RollRad=.52*Rudder*DeltaSeconds;
			Fly.YawRad=Rudder*DeltaSeconds;
			Fly.PitchRad=(T>.73 && T<1.415 ? .271 : T>3.207 && T<3.731 ? -.113 : 0.)*DeltaSeconds;
			if (T<4.59) { AimAt(FVector2D(0.,-1.35*FMath::SmoothStep(.26,1.089,T))); }
			if (T>1.528) { Shot(TEXT("29_liftoff")); }
			if (T>2.174 && T<4.094)
			{
				SetView(Camera);
				if (Camera->GetAttachParentActor()!=Ship)
				{
					Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform);
				}
				const double Side=FMath::Lerp(-.069,.089,FMath::SmoothStep(2.174,4.061,T));
				const FVector From(7.548,Side,.421);
				Camera->SetActorRelativeLocation(From*100.);
				Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(FVector(7.301,0.,.137)-From,FVector::UpVector).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(89.f);
				if (T>2.645) { Shot(TEXT("30_starboard")); }
				if (T>3.845) { Shot(TEXT("31_port")); }
			}
			else if (T>=4.094)
			{
				if (Camera->GetAttachParentActor()==Ship) { Camera->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); }
				SetView(Ship);
			}
			if (T>5.472) { Shot(TEXT("32_horizon")); }
			const auto* L=Transfer->Pedal(0);
			const auto* R=Transfer->Pedal(1);
			const double Delta=R->GetRelativeLocation().X-L->GetRelativeLocation().X;
			Fit.LeftTravel=FMath::Min(Fit.LeftTravel,Delta);
			Fit.RightTravel=FMath::Max(Fit.RightTravel,Delta);
			Fit.MaxPitch=FMath::Max(Fit.MaxPitch,FMath::Abs(Axes.Pitch.Position));
			Fit.MaxRoll=FMath::Max(Fit.MaxRoll,FMath::Abs(Axes.Bank.Position));
			Fit.LiftHeightM=FMath::Max(Fit.LiftHeightM,Ship->LandingGapM());
			Point->SetNumberField(TEXT("rudder_cm"),Delta);
			if (T>5.977)
			{
				Run.Check(!Ship->IsLanded() && Fit.LiftHeightM>8.,FString::Printf(TEXT("liftoff gap %.1f m"),Fit.LiftHeightM));
				Run.Check(Fit.LeftTravel< -2. && Fit.RightTravel>2. && Fit.MaxPitch>.09 && Fit.MaxRoll>.09,
					FString::Printf(TEXT("opposing travel %.1f / %.1f cm, column %.2f / %.2f"),
						Fit.LeftTravel,Fit.RightTravel,Fit.MaxPitch,Fit.MaxRoll));
				Run.Check(Fit.HeelFrames>120 && Fit.AnkleCm<2.4 && Fit.BallCm<2.1,
					FString::Printf(TEXT("foot contact %d samples, worst ankle %.2f cm toe %.2f cm"),
						Fit.HeelFrames,Fit.AnkleCm,Fit.BallCm));
				Run.Check(Fit.PalmPeakMps<7.6,FString::Printf(TEXT("peak wrist travel %.2f m/s"),Fit.PalmPeakMps));
				Run.Check(Ship->PilotGlance()<.01 && FMath::Abs(Axes.Yaw.Position)<.015 && FMath::Abs(Delta)<.15,
					TEXT("camera and pedals returned to neutral"));
				Run.Aim=FVector2D::ZeroVector;
				Next();
			}
		}
		else if (PhaseNumber==11)
		{
			// Drop a pair of uncommitted detents on a change of
			// viewpoint. Opening the map should also cancel the stroke.
			// No direct access to the controller's timers or switch state.
			Fly.bBrake=true;
			const auto& Starboard=Transfer->Hands[1];
			if (Fit.CancelStep<=2) { AimAt(Focus(Key::Cabin)*FMath::SmoothStep(.08,.69,T)); }
			else if (Fit.CancelStep==4 || Fit.CancelStep==5)
			{
				AimAt(Focus(Key::Cabin)*FMath::SmoothStep(1.59,2.17,T));
			}
			if (Fit.CancelStep==0 && T>.844)
			{
				Run.Check(Ship->FocusedCockpitSwitch()==Key::Cabin,TEXT("selector in reach after takeoff"));
				Fly.bPanelClick=true;
				++Fit.CancelStep;
				Fit.TimedSec=T;
			}
			else if (Fit.CancelStep==1 && T-Fit.TimedSec>.063)
			{
				Fly.bPanelClick=true;
				++Fit.CancelStep;
			}
			else if (Fit.CancelStep==2)
			{
				Run.Check(Starboard.Active.Key==Key::Cabin && Starboard.Waiting.Key==Key::Cabin,
					TEXT("two detents pending before the view change"));
				Fly.bSwapView=true;
				Fly.bLook=false;
				++Fit.CancelStep;
			}
			else if (Fit.CancelStep==3 && T>1.426)
			{
				Run.Check(Ship->IsThirdPersonCamera() && !Starboard.Busy() && Starboard.Aborted==3
					&& Ship->CabinLightMode()==1,TEXT("changing view cancels the reach and the repeat"));
				Fly.bSwapView=true;
				Run.Aim=FVector2D::ZeroVector;
				++Fit.CancelStep;
			}
			else if (Fit.CancelStep==4 && T>2.346)
			{
				Run.Check(Ship->FocusedCockpitSwitch()==Key::Cabin,TEXT("selector usable after returning to the helm"));
				Fly.bPanelClick=true;
				Fit.TimedSec=T;
				++Fit.CancelStep;
			}
			else if (Fit.CancelStep==5 && T-Fit.TimedSec>.095)
			{
				Fly.bMap=true;
				++Fit.CancelStep;
			}
			else if (Fit.CancelStep==6 && T>2.951)
			{
				Run.Check(Ship->IsMapOpen() && !Starboard.Busy() && Starboard.Aborted==4 && Starboard.Applied==4
					&& Ship->CabinLightMode()==1,TEXT("opening the map cancels a new selector stroke"));
				Fly.bMap=Ship->IsMapOpen();
				++Fit.CancelStep;
			}
			else if (T>3.651)
			{
				Run.Check(!Ship->IsMapOpen() && Starboard.Applied==4 && Ship->CabinLightMode()==1,
					TEXT("no stale command on return from the map"));
				Run.Next(*Camera);
			}
		}
