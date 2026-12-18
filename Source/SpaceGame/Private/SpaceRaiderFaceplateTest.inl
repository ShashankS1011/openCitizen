		// Optional preflight before the original helm, launch and bank.
		// The observer views leave the real pilot in control of the ray.
		// All gestures are mouse deltas, wheel notches or ordinary clicks.
		auto& C=Run.Plate;
		const auto* Transfer=Ship->TransferEquipment();
		const auto* Dial=Ship->CockpitKey(H::Limit);
		if (!Transfer || !IsValid(Dial) || T>11.)
		{
			Run.Check(false,TEXT("instrument, glove and timely phase required for faceplate test"));
			Run.Next(*Camera);
			return;
		}
		const auto& Wheel=Transfer->Governor;
		const auto* Mfd=Ship->CockpitMfd(0);
		const FTransform& Panel=Mfd->GetRelativeTransform();
		const auto PlayerLens=[&]()
		{
			if (PC->GetViewTarget()==Ship) { return; }
			if (Camera->GetAttachParentActor()==Ship) { Camera->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); }
			PC->SetViewTarget(Ship);
			if (AHUD* Overlay=PC->GetHUD()) { Overlay->bShowHUD=true; }
		};
		const auto AimPoint=[this](const FVector& ShipCm)
		{
			const FRotator A=(ShipCm-Ship->CockpitEyeLocalM()*100.).Rotation();
			return FVector2D(FMath::DegreesToRadians(A.Yaw),FMath::DegreesToRadians(A.Pitch));
		};
		const auto Switch=[&](int32 Key)
		{
			const auto Local=H::ContactCm(Key);
			return AimPoint(Panel.TransformPosition(FVector(Local.x,Local.y,Local.z)));
		};
		const auto Pixel=[&](FVector2D UV)
		{
			const auto Size=Mfd->PhysicalSizeCm();
			return Panel.TransformPosition(FVector(0.,(.5-UV.X)*Size.X,(.5-UV.Y)*Size.Y));
		};
		const auto Steer=[&](FVector2D Aim)
		{
			Input.bLook=true;
			Input.Look=Aim-Run.Aim;
			Run.Aim=Aim;
		};
		const auto Tap=[&](const TCHAR* Id)
		{
			const bool bHit=Ship->FocusedCockpitMfd()==0 && Mfd->HoveredButtonId()==Id;
			Run.Check(bHit,FString::Printf(TEXT("pointed at %s, found %s"),Id,*Mfd->HoveredButtonId()));
			Input.bPanelClick=bHit;
		};
		const FVector2D Heat(.443,.053),Cooling(.246,.752),PowerTab(.077,.053);
		const auto OnLimit=Switch(H::Limit);
		const double Live=Ship->Handling().Governor;
		if (TestPhase==20)
		{
			// Square to the glass first. Check the four repeater lenses
			// share the moving actuator materials, including power loss.
			const auto& Mount=Ship->CockpitMfd(T<2.15 ? 0 : 1)->GetRelativeTransform();
			CabinView(Mount.TransformPosition(FVector(33.,0.,-4.55))*.01,
				Mount.TransformPosition(FVector(0.,0.,-4.55))*.01,91.f);
			if (T>1.59) { Record(TEXT("17_port_frame")); }
			if (T>2.62) { Record(TEXT("18_starboard_frame")); }
			if (T>3.07)
			{
				int32 Lights=0;
				if (const auto* Frame=Ship->InstrumentFrame())
				{
					for (int32 Key : {H::Start,H::Assist,H::Gear,H::Ramp})
					{
						const auto* Cap=Ship->CockpitKey(Key);
						if (!Cap) { continue; }
						bool bShared=false;
						for (int32 I=0; I<Cap->GetNumMaterials(); ++I)
						{
							const auto* Lens=Cap->GetMaterial(I);
							if (!Cast<UMaterialInstanceDynamic>(Lens)) { continue; }
							for (int32 J=0; J<Frame->GetNumMaterials(); ++J) { bShared|=Frame->GetMaterial(J)==Lens; }
						}
						Lights+=bShared;
					}
				}
				Run.Check(Ship->HasWyvernFaceplate()!=C.bReference && Lights==(C.bReference ? 0 : 4),
					FString::Printf(TEXT("sealed panel %d, paired indicators %d"),Ship->HasWyvernFaceplate(),Lights));
				const bool bLettered=!C.bReference && !FParse::Param(FCommandLine::Get(),TEXT("NoWyvernInk"));
				const UTexture2D* Sheet=Ship->InstrumentType();
				Run.Check(bLettered ? (Sheet && Sheet->GetSizeX()==512 && Sheet->GetSizeY()==512 && Sheet->GetResource()) : !Sheet,
					bLettered ? TEXT("panel lettering 512 sq resident") : TEXT("panel fallback font"));
				Run.Check(Ship->HasPilot() && !Ship->IsSeatTransitioning() && Mfd->HasLeasedRenderTarget() &&
					Ship->CockpitMfd(1)->HasLeasedRenderTarget(),TEXT("both displays lit at idle"));
				Next();
			}
		}
		else if (TestPhase==21)
		{
			Steer(OnLimit*FMath::SmoothStep(.03,.46,T));
			const double S=FMath::SmoothStep(.0,2.71,T);
			CabinView(Panel.TransformPosition(FVector(21.+3.*S,-8.7-3.*S,-8.2-1.3*S))*.01,
				Panel.TransformPosition(FVector(0.,.8,-17.4))*.01,static_cast<float>(83.-13.*S));
			if (T>.52) { Record(TEXT("19_dry_dial")); }
			if (T>.74 && TestNote==0)
			{
				Run.Check(Ship->FocusedCockpitSwitch()==H::Limit,TEXT("wheel aligned with the governor"));
				Input.GovernorStep=-1;
				C.SetAt=T;
				++TestNote;
			}
			if (TestNote>0)
			{
				const double E=T-C.SetAt;
				if (E>0. && E<.23)
				{
					C.bImmediate|=Live<.99 && (C.bReference || C.DialDegrees>119.7);
					C.bRaised|=Wheel.Active;
				}
				if (TestNote==1 && E>.16) { Input.GovernorStep=-2; ++TestNote; }
				if (TestNote==2 && E>.44) { Input.GovernorStep=-1; ++TestNote; }
				if (TestNote==3 && E>.64) { Input.GovernorStep=-1; ++TestNote; }
				if (E>.14) { Record(TEXT("20_reach")); }
				if (E>.311) { Record(TEXT("21_rotary")); }
				if (E>1.63) { Record(TEXT("22_half_limit")); }
				if (Wheel.Active && Wheel.Age>.25 && Animator->GetShipErgonomicPose().LeftMfdReachAlpha>.97f)
				{
					const FVector Goal=Dial->GetRelativeTransform().TransformPosition(FVector(2.45,0.,Wheel.PadCm));
					const double Error=FVector::Distance(Goal,Left.IndexTip);
					if (C.FirstContact<0.) { C.FirstContact=E; }
					C.Closest=FMath::Min(C.Closest,Error);
					C.Furthest=FMath::Max(C.Furthest,Error);
					C.Twist=FMath::Max(C.Twist,FMath::Abs(Wheel.TwistDeg));
					++C.Drove;
				}
				if (E>2.08)
				{
					const bool bHalf=FMath::Abs(Live-.5)<.002 && FMath::Abs(C.DialDegrees-wyvern::faceplate::Degrees(.5))<.2;
					Run.Check(C.bImmediate && bHalf && TestNote==4 && !Wheel.Active && !Wheel.Settling(),
						FString::Printf(TEXT("speed %.0f%%, pointer %.2f, governor immediate %d"),Live*100.,C.DialDegrees,C.bImmediate));
					if (!C.bReference)
					{
						Run.Check(C.bRaised && C.FirstContact>.21 && C.FirstContact<.43 && C.Drove>4 && C.Twist>12.,
							FString::Printf(TEXT("dial reached at %.3fs, %d contact frames, twist %.1f degrees"),C.FirstContact,C.Drove,C.Twist));
						Run.Check(C.Closest<1.9 && C.Furthest<2.9,
							FString::Printf(TEXT("glove to moving cap %.2f to %.2f cm"),C.Closest,C.Furthest));
					}
					Run.Check(Left.Error()<2. && Left.ThumbError()<2.,TEXT("left hand back on the quadrant"));
					Next();
				}
			}
		}
		else if (TestPhase==22)
		{
			PlayerLens();
			const double Shift=FMath::SmoothStep(.47,.71,T)*(1.-FMath::SmoothStep(1.35,1.78,T));
			Steer(FMath::Lerp(OnLimit,Switch(H::Assist),Shift));
			if (T>.31 && TestNote==0) { Input.GovernorStep=1; ++TestNote; }
			if (TestNote==1 && T>.344 && T<.6 && Wheel.Active) { C.bBrokeFocus=true; }
			if (T>1.03) { Record(TEXT("23_shift_focus")); }
			if (TestNote==1 && T>1.17)
			{
				Run.Check((C.bBrokeFocus || C.bReference) && Ship->FocusedCockpitSwitch()==H::Assist && !Wheel.Active &&
					!Wheel.Settling() && FMath::Abs(Live-.6)<.002 && Left.ThumbError()<2.,
					FString::Printf(TEXT("shift to assist releases hand, setting %.0f%%"),Live*100.));
				++TestNote;
			}
			if (T>2.03 && TestNote==2) { Input.GovernorStep=2; ++TestNote; }
			if (T>2.36) { Record(TEXT("24_clockwise")); }
			if (T>3.23)
			{
				Run.Check(!Wheel.Active && FMath::Abs(Live-.8)<.002,TEXT("clockwise return to 80 percent"));
				Next();
			}
		}

		else if (TestPhase==23)
		{
			const double S=FMath::SmoothStep(1.4,2.03,T)*(1.-FMath::SmoothStep(2.72,3.51,T));
			FollowWyvernFinger(Panel,S,CabinView);
			const auto Tab=AimPoint(Pixel(Heat));
			const auto TabApproach=FMath::Lerp(OnLimit,Tab,FMath::SmoothStep(.03,.44,T));
			Steer(FMath::Lerp(TabApproach,AimPoint(Pixel(Cooling)),FMath::SmoothStep(.83,1.45,T)));
			if (T>.687 && TestNote==0) { Tap(TEXT("mfd_tab_3")); ++TestNote; }
			if (T>1.19) { Record(TEXT("25_heat")); }
			if (T>1.71) { Record(TEXT("26_highlight")); }
			if (T>2.06 && TestNote==1)
			{
				Run.Check(!Ship->CoolingLoop().Rapid,TEXT("no coolant change on approach"));
				Tap(TEXT("mfd_heat_rapid"));
				C.PressAt=T;
				++TestNote;
			}
			if (TestNote==2)
			{
				const double E=T-C.PressAt;
				if (E>.151) { Record(TEXT("27_approach")); }
				if (E>.268) { Record(TEXT("28_touch")); }
				if (E>.375) { Record(TEXT("29_confirmation")); }
				if (Mfd->MfdApproach()>.03 && Mfd->MfdApproach()<1. && !Ship->CoolingLoop().Rapid) { ++C.Approaches; }
				if (Mfd->MfdContactSeconds()>=0. && Ship->CoolingLoop().Rapid)
				{
					if (C.ContactAt<0.) { C.ContactAt=T; }
					++C.Replies;
					C.NearGlass=FMath::Min(C.NearGlass,FVector::Dist(Left.IndexTip,Pixel(Cooling)));
				}
			}
			if (T>3.58)
			{
				const double Delay=C.ContactAt-C.PressAt;
				Run.Check(Delay>.21 && Delay<.48 && Ship->CoolingLoop().Rapid && C.NearGlass<2.,
					FString::Printf(TEXT("pump at %.3f s, tip %.2f cm"),Delay,C.NearGlass));
				Run.Check((C.bReference || C.Approaches>1) && C.Replies>1 && Mfd->MfdContactSeconds()<0.,
					FString::Printf(TEXT("panel response %d incoming, %d met, then clear"),C.Approaches,C.Replies));
				Next();
			}
		}
		else if (TestPhase==24)
		{
			PlayerLens();
			const auto Power=AimPoint(Pixel(PowerTab));
			const auto Page=FMath::Lerp(AimPoint(Pixel(Cooling)),Power,FMath::SmoothStep(1.06,1.53,T));
			Steer(FMath::Lerp(Page,OnLimit,FMath::SmoothStep(2.32,2.92,T)));
			if (T>.43 && TestNote==0) { Tap(TEXT("mfd_heat_rapid")); ++TestNote; }
			if (T>.742) { Record(TEXT("30_first_person")); }
			if (T>1.76 && TestNote==1) { Tap(TEXT("mfd_tab_0")); ++TestNote; }
			if (T>3.15)
			{
				Run.Check(!Ship->CoolingLoop().Rapid && Mfd->GetActiveMfdPage()==ESpaceMfdPage::Power
					&& Mfd->MfdContactSeconds()<0. && Mfd->MfdApproach()<0.,TEXT("normal coolant and power page, feedback cleared"));
				Next();
			}
		}
		else if (TestPhase==25)
		{
			if (TestNote<2) { Steer(OnLimit); }
			if (T>.29 && TestNote==0)
			{
				Input.GovernorStep=2;
				C.SetAt=T;
				++TestNote;
			}
			if (TestNote==1)
			{
				if (T>C.SetAt+.261) { Record(TEXT("31_grasp")); }
				if (T>C.SetAt+.344)
				{
					Run.Check((C.bReference || Wheel.Active) && Live>.99 && Ship->FocusedCockpitSwitch()==H::Limit,
						TEXT("leave while hand still on the selector"));
					Input.bLeave=true;
					++TestNote;
				}
			}
			if (TestNote==2 && Ship->PilotChairMoving())
			{
				C.bStood=true;
				if (Ship->SeatTransitionProgress()>.146) { Record(TEXT("32_release")); }
			}
			if (TestNote==2 && !Ship->HasPilot())
			{
				Run.Check(C.bStood && !Wheel.Active && !Wheel.Settling() && !Transfer->Turning.Cap.IsValid()
					&& !Ship->IsTouchingMfd() && Walker->IsAboard(),TEXT("seat and hands released, no retained dial"));
				Ship->SeatPilot(Walker);
				Ship->SetThirdPersonCamera(false);
				PlayerLens();
				Run.Aim=FVector2D::ZeroVector;
				Next();
				TestPhase=1;
			}
		}

