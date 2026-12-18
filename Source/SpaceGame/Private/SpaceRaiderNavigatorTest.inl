		// -RaiderSeatTest -CheckNavigator exercises the mechanisms and
		// registry before the ordinary animated pilot approach. The actual
		// companion uses the same public methods and brings its own body.
		const bool bConcurrent=TestPhase>=14;
		const int32 GuestId=bConcurrent ? PassengerId : 1867249;
		constexpr int32 CrewId=1867250;
		const auto* Navigator=Ship->NavigatorEquipment();
		if (!Navigator || !Navigator->HasReader() || !Navigator->Chair() || !Navigator->Tablet() || T>(TestPhase==18 ? 39. : 14.))
		{
			Run.Check(false,FString::Printf(TEXT("navigator present and moving by phase %d t %.2f"),TestPhase,T));
			Run.Next(*Camera);
			return;
		}
		Walker->Script=Walk;
		if (bConcurrent) { SetView(Ship); }
		else
		{
			if (Camera->GetAttachParentActor()!=Ship) { Camera->AttachToActor(Ship,FAttachmentTransformRules::KeepWorldTransform); }
			SetView(Camera);
		}
		const auto Frame=[this](const FVector& From,const FVector& To,float Fov)
		{
			Camera->SetActorRelativeLocation(From*100.);
			Camera->SetActorRelativeRotation(FRotationMatrix::MakeFromXZ(To-From,FVector::UpVector).Rotator());
			Camera->GetCameraComponent()->SetFieldOfView(Fov);
		};
		const auto NavigatorPose=Navigator->Pose();
		const auto Log=Navigator->Duty();
		FTransform Traveller;
		const bool bLocated=Ship->NavigatorRoot(GuestId,Traveller);
		if (Ship->NavigatorPerson()==GuestId)
		{
			++Run.NavChecks;
			Run.bNavAligned &= Run.NavTicket==Navigator->ClaimId() && Navigator->InRegister() &&
				(bLocated==NavigatorPose.Rider) && !Ship->NavigatorReady(CrewId);
		}
		auto Reading=MakeShared<FJsonObject>();
		Reading->SetNumberField(TEXT("phase"),TestPhase);
		Reading->SetNumberField(TEXT("time_s"),T);
		Reading->SetNumberField(TEXT("frame_ms"),1000.*DeltaSeconds);
		Reading->SetNumberField(TEXT("ticket"),Navigator->ClaimId());
		Reading->SetNumberField(TEXT("pilot_yaw"),P.Yaw);
		Reading->SetNumberField(TEXT("port_yaw"),NavigatorPose.Seat.Yaw);
		Reading->SetNumberField(TEXT("port_panel"),NavigatorPose.Panel);
		Reading->SetNumberField(TEXT("port_sit"),NavigatorPose.Seat.Sitting);
		Reading->SetNumberField(TEXT("port_hand"),NavigatorPose.Seat.Hands);
		Reading->SetNumberField(TEXT("port_clip"),NavigatorPose.Seat.ClipWeight);
		Reading->SetNumberField(TEXT("press"),Log.Reach);
		Reading->SetNumberField(TEXT("reply"),Log.Meet);
		Reading->SetNumberField(TEXT("marks"),Log.Marks);
		Reading->SetNumberField(TEXT("signed"),static_cast<int32>(Log.Logged));
		if (Log.Reach>0.)
		{
			const FVector Tab=Ship->ToShipM(Navigator->LogTabCm());
			Reading->SetStringField(TEXT("tab_m"),Tab.ToString());
			Run.bSawNavTouch |= Log.Reach>.999 && Log.Confirm>.78 && NavigatorPose.Panel<8.1
				&& FVector::Dist(Tab,FVector(6.096,-.756,1.198))<.013;
		}
		else if (Run.bSawNavTouch) { Run.bSawNavWithdrawal=true; }
		Run.bSawNavReply |= Log.Meet>.61 && Ship->IsLookingAft() && Log.Reach<.24;
		Reading->SetBoolField(TEXT("reader"),Navigator->Screen()->IsPowered());
		Reading->SetBoolField(TEXT("hold"),Ship->NavigatorInTransit());
		Reading->SetBoolField(TEXT("aft"),Ship->IsLookingAft());
		Reading->SetBoolField(TEXT("glance"),Ship->IsPortGlanceHeld());
		Reading->SetStringField(TEXT("eye_cm"),ChairView.GetLocation().ToString());
		Reading->SetStringField(TEXT("view_deg"),ChairView.Rotator().ToString());
		if (bLocated) { Reading->SetStringField(TEXT("port_feet_m"),Ship->ToShipM(Traveller.GetLocation()).ToString()); }
		Run.Samples.Add(MakeShared<FJsonValueObject>(Reading));
		const auto LookAft=[this,&Fly,&Run](double Alpha)
		{
			const FVector2D Want=Ship->NavigatorLookRad()*Alpha;
			Fly.bLook=true;
			Fly.Look=Want-Run.Aim;
			Run.Aim=Want;
		};
		switch (TestPhase)
		{
		case 8:
		{
			Frame({5.665,.424,1.634},{5.65,-.773,.83},84.f);
			if (T>1.2) { Shot(TEXT("16_station")); }
			if (T>1.82)
			{
				Run.Check(Navigator->HasIndicator(),TEXT("individual P02 chair and reader telltale fitted"));
				TArray<FVector> Path;
				const bool bWalk=Ship->NavigatorRouteCm(Path);
				bool bForward=bWalk && Path.Num()>=7;
				for (int32 I=1; I<Path.Num(); ++I)
				{
					const FVector Span=Ship->GetActorQuat().UnrotateVector(Path[I]-Path[I-1])*.01;
					bForward &= Span.X>.05 && FMath::Abs(Span.Y)<.23 && FMath::Abs(Span.Z)<.51*Span.X;
				}
				Run.Check(bForward && Path.Last().Equals(Ship->NavigatorAisleCm(),.05)
					&& FVector::Dist(Path[0],Ship->NavigatorWaveCm())>160.,
					FString::Printf(TEXT("continuous walk from fitted toe, %d stops"),Path.Num()));
				if (!Ship->ReserveNavigator(GuestId,TEXT("Transit check")))
				{
					Run.Check(false,FString::Printf(TEXT("reserved P02, stations %d live slots %d"),
						Ship->ShipSmartStationCount(),Ship->RegisteredShipSmartSlotCount()));
					Run.Next(*Camera);
					return;
				}
				Run.NavTicket=Navigator->ClaimId();
				FSpaceSmartObjectClaim OtherClaim;
				Run.Check(Ship->NavigatorSeatOccupied()
					&& !Ship->ShipSmartObjects().ClaimSlotById(Navigator->SlotId(),CrewId,OtherClaim)
					&& !Ship->ReserveNavigator(CrewId,TEXT("Crew")) && !Ship->ReleaseNavigator(CrewId),
					TEXT("one active claim for the copilot post"));
				Run.Check(Ship->NavigatorInAisle() && !Ship->RampBlocked(false).IsEmpty()
					&& !Ship->BoardNavigator(GuestId),TEXT("ramp held until traveller is clear"));
				Next();
			}
			break;
		}
		case 9:
			Frame({5.21,.365,1.57},{5.79,-.256,.744},98.f);
			if (T>1.35) { Shot(TEXT("17_yield")); }
			if (T>2.5 && Ship->NavigatorReady(GuestId))
			{
				Run.Check(P.X>6.71 && P.Yaw<.1 && NavigatorPose.Seat.Yaw>72. && NavigatorPose.Panel>89.,
					TEXT("empty pilot seat forward before boarding"));
				Run.Check(Ship->BoardNavigator(GuestId) && !Ship->StandNavigator(GuestId)
					&& !Ship->ReleaseNavigator(GuestId),TEXT("stand and release denied while sitting down"));
				Next();
			}
			break;
		case 10:
			Frame({5.52,.235,1.588},{5.943,-.792,1.005},78.f);
			if (T>2.48) { Shot(TEXT("18_pivot")); }
			if (T>3.91 && Ship->NavigatorSeated(GuestId))
			{
				Ship->RefreshShipSmartObjectTransforms();
				Run.Check(Navigator->InRegister() && Navigator->ClaimId()==Run.NavTicket &&
					NavigatorPose.Panel<8.1 && Ship->NavigatorRoot(GuestId,Traveller),
					TEXT("seated claim and panel retained on registry refresh"));
				Next();
			}
			break;
		case 11:
			Frame({5.485,-.759,1.36},{6.145,-.837,1.238},62.f);
			if (T>1.68) { Shot(TEXT("19_readout")); }
			if (T>2.45 && !Ship->NavigatorInAisle())
			{
				Run.Check(P.Yaw>168. && Navigator->Screen()->IsPowered() &&
					Navigator->Screen()->CurrentRefreshTier()!=ESpaceScreenRefreshTier::Sleeping,
					TEXT("pilot access restored with P02 route display powered"));
				Run.Check(Log.Marks==1 && Run.bSawNavTouch && Run.bSawNavWithdrawal,
					TEXT("sign in at the reader tab then return hand to seat"));
				Run.Check(Ship->StandNavigator(GuestId),TEXT("rise from P02 at a safe berth"));
				Next();
			}
			break;
		case 12:
			Frame({5.66,.423,1.58},{5.84,-.735,1.018},78.f);
			if (T>3.78) { Shot(TEXT("20_fold")); }
			if (T>5.41 && Ship->NavigatorReady(GuestId))
			{
				const int32 PortSlot=Navigator->SlotId();
				const bool bReleased=Ship->ReleaseNavigator(GuestId);
				Run.Check(Run.bNavAligned && Run.NavChecks>80 && !bLocated && NavigatorPose.Panel>89. &&
					!Navigator->Screen()->IsPowered() && bReleased,
					FString::Printf(TEXT("safe exit following %d frames in register"),Run.NavChecks));
				FSpaceSmartObjectClaim Crew;
				auto& Book=Ship->ShipSmartObjects();
				const bool bFree=Book.ClaimSlotById(PortSlot,CrewId,Crew,false);
				Run.Check(bFree && Crew.SlotName==TEXT("station_navigator") &&
					Crew.EntryStandWorldCm.Equals(Ship->FromShipM(FVector(5.19,.055,0.)),.5),
					TEXT("crew can reclaim same slot at clear centre entry"));
				if (bFree)
				{
					Run.Check(Ship->NavigatorSeatOccupied() && !Ship->NavigatorInTransit() &&
						!Ship->ReserveNavigator(GuestId,TEXT("Duplicate")),TEXT("crew reservation excludes a second occupant"));
					Run.Check(Book.ReleaseClaim(Crew.ClaimHandle,CrewId) && !Ship->NavigatorSeatOccupied(),TEXT("crew slot returned"));
				}
				FSpaceSmartObjectClaim LocalStation;
				const bool bAtPost=Book.ClaimSlotById(PortSlot,CrewId,LocalStation,true);
				Run.Check(bAtPost && Ship->NavigatorSeatOccupied() && !Ship->ReserveNavigator(GuestId,TEXT("Duplicate")),
					TEXT("local operator holds the same port seat"));
				if (bAtPost)
				{
					Run.Check(Book.ReleaseClaim(LocalStation.ClaimHandle,CrewId) && !Ship->NavigatorSeatOccupied(),
						TEXT("local slot returned"));
				}
				Next();
			}
			break;
		case 13:
			Frame({5.09,.21,1.42},{6.27,-.38,.958},87.f);
			if (T>3.28 && !Ship->NavigatorInAisle())
			{
				Run.Check(P.Yaw>168. && !Ship->NavigatorSeatOccupied() && NavigatorPose.Seat.Yaw<.1,
					TEXT("both chairs reset before pilot walk-up"));
				Camera->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
				SetView(Walker);
				Run.Timer=0.;
				TestPhase=1;
			}
			break;
		case 14:
			Fly.Up=T<.95 ? 1. : 0.;
			if (T<.58)
			{
				if (T>.21) { Shot(TEXT("21_hold")); }
			}
			else { LookAft(FMath::SmoothStep(.58,1.3,T)); }
			if (T>1.73) { Shot(TEXT("22_aisle")); }
			if (T>2.26 && Ship->NavigatorReady(GuestId))
			{
				Ship->RequestDeparture();
				Run.Check(Ship->HasPilot() && Ship->IsLanded() && Ship->DepartureSeconds()==0. && Ship->IsRampOpen(),
					TEXT("manual lift and departure refused during arrival"));
				Run.Check(Ship->IsLookingAft() && FMath::Abs(ChairView.Rotator().Yaw+147.)<1. &&
					FVector::Dist(ChairView.GetLocation(),FVector(663.5,-23.8,141.9))<4.9,
					TEXT("pilot sees open P02 over left shoulder"));
				Run.Check(Ship->BoardNavigator(GuestId),TEXT("P02 starts while pilot at helm"));
				Next();
			}
			break;
		case 15:
			LookAft(1.);
			if (T>2.26) { Shot(TEXT("23_swivel")); }
			if (T>4.17) { Shot(TEXT("24_route")); }
			if (T>5.93 && Ship->NavigatorSeated(GuestId))
			{
				Run.Check(Run.bSawNavReply,TEXT("passenger looks towards pilot after sign in"));
				Run.Check(Ship->HasPilot() && !Ship->NavigatorInTransit() && Ship->RampBlocked(false).IsEmpty(),
					TEXT("departure unlocked at occupied detent"));
				Next();
			}
			break;
		case 16:
			if (T>.91 && !Run.Aim.IsNearlyZero())
			{
				Run.Aim=FVector2D::ZeroVector;
				Run.Check(!Ship->IsLookingAft() && FMath::Abs(ChairView.Rotator().Yaw)<.1 &&
					FVector::Dist(ChairView.GetLocation(),Ship->CockpitEyeLocalM()*100.)<1.7,TEXT("RMB release recentres the helm"));
				Ship->RequestDeparture();
			}
			if (T>1.7 && Ship->IsRampShut() && Ship->EngineSpoolProgress()>.96) { Next(); }
			break;
		case 17:
		{
			const auto Read=Ship->ReadPad(Outpost->Pads()[0]);
			Fly.Up=Read.PositionM.z<15. && T<2.4 ? 1. : 0.;
			Fly.bBrake=Fly.Up==0. && T<3.2;
			Fly.YawRad=T>.61 && T<1.57 ? DeltaSeconds*.203 : 0.;
			Fly.bGlancePort=T>1.65 && T<4.27;
			if (T>3.67) { Shot(TEXT("25_riding")); }
			if (T>4.26)
			{
				Run.Check(!Ship->IsLanded() && Read.PositionM.z>6. && !Ship->StandNavigator(GuestId)
					&& Ship->NavigatorSeated(GuestId),TEXT("rider secured in flight"));
				Run.Check(Log.Marks>=2,TEXT("departure noted by passenger"));
				Run.Check(Ship->IsLookingAft() && Ship->IsPortGlanceHeld() &&
					FMath::Abs(ChairView.Rotator().Yaw+147.)<1. && Cockpit->FieldOfView<=75.f,
					TEXT("held port glance while crossing the pad"));
				Run.Check(Run.bNavAligned && Navigator->InRegister() && Run.NavChecks>180,
					FString::Printf(TEXT("moving station retained identity for %d samples"),Run.NavChecks));
				Fly.bAutoLand=true;
				Next();
			}
			break;
		}
		case 18:
			if (T>1. && Ship->IsLanded() && !Ship->IsAutoLanding())
			{
				Ship->SetRamp(true);
				if (Ship->IsRampOpen())
				{
					Run.Check(!Ship->IsLookingAft() && !Ship->IsPortGlanceHeld() &&
						FMath::Abs(ChairView.Rotator().Yaw)<.1,TEXT("forward view restored on approach"));
					Run.Check(Ship->StandNavigator(GuestId),TEXT("disembark after a full touchdown"));
					Next();
				}
			}
			break;
		case 19:
			Fly.Up=1.;
			if (T>3.8 && Ship->NavigatorReady(GuestId))
			{
				Fly.Up=0.;
				Run.Check(Ship->NavigatorInTransit() && Ship->IsLanded() && Ship->IsRampOpen()
					&& !Ship->SetRamp(false),TEXT("pilot cannot lift or close ramp on a departing guest"));
				Run.Check(Ship->ReleaseNavigator(GuestId),TEXT("departed traveller released"));
				Next();
			}
			break;
		case 20:
			if (T>1.77 && !Ship->NavigatorInAisle())
			{
				Run.Check(Ship->NavigatorPerson()==INDEX_NONE && !Ship->NavigatorInTransit()
					&& Ship->RampBlocked(false).IsEmpty(),TEXT("empty ramp and no stale hold"));
				Run.Next(*Camera);
			}
			break;
		default: break;
		}
		if (Picture) { Reading->SetStringField(TEXT("image"),Picture); }
		Ship->Script=Fly;
