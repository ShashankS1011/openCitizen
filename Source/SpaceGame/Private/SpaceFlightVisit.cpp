#include "SpaceFlightVisit.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDayTrip.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceGameMode.h"
#include "SpaceFlightMemory.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceWyvernNavigator.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

void FSpaceFlightVisit::Begin(ASpaceShip& Craft)
{
	*this = {};
	Craft.SetDoorsLocked(false);
	Craft.SetRamp(true);
	Craft.SetThirdPersonCamera(false);
}

double FSpaceFlightVisit::ClipTime(const double NormalTime) const
{
	static const bool bAtRamp = FParse::Param(FCommandLine::Get(),TEXT("VisitClipAtRamp"));
	static const bool bAtSeat = FParse::Param(FCommandLine::Get(),TEXT("VisitClipAtSeat"));
	static const bool bAtPrint = FParse::Param(FCommandLine::Get(),TEXT("VisitClipAtPrint"));
	if (bAtPrint) { return PrintTime < 0. ? -10000. : Total - PrintTime; }
	if (!bAtRamp && !bAtSeat) { return NormalTime; }
	const double Origin = bAtSeat ? SeatTime : RampTime;
	return Origin < 0. ? -10000. : Total - Origin;
}

void FSpaceFlightVisit::Step(ASpaceGameMode& Game,ASpaceSite& Place,ASpaceCharacter& Host,
	ASpaceShip& Craft,ACameraActor& Camera,bool& bObserve,const int32 Id,const FString& Folder,const double Dt)
{
	if (Done()) { return; }
	using State = EPhase;
	auto* Controller = Game.GetWorld()->GetFirstPlayerController();
	if (!Controller) { Failure = TEXT("no view"); return; }
	Time += Dt;
	Total += Dt;
	const bool bPicture = Id==284 || Id==285;
	const bool bPortrait = Id==285;
	const bool bFly = Id==217 || bPicture;
	const bool bRecall = Id==218;
	auto& Pages = Game.Menu();
	const auto Advance = [this](State Next)
	{
		UE_LOG(LogTemp,Display,TEXT("[window-seat-test] step %d after %.2fs (%.2fs)"),int(Next),Time,Total);
		Phase = Next;
		Time = 0.;
	};
	const auto Photo = [&Folder,Id](const TCHAR* Tag)
	{
		if (!FScreenshotRequest::IsScreenshotRequested())
		{
			const auto File = FString::Printf(TEXT("wyvern_%d_%s.png"),Id,Tag);
			FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,File),true,false);
		}
	};
	Host.Script = ASpaceCharacter::FCommands();
	Craft.Script = ASpaceShip::FCommands();
	if (Phase == State::Look)
	{
		if (Time > 10.) { Failure=TEXT("no reachable contact"); return; }
		if (Time < .38 || !Craft.IsRampOpen()) { return; }
		// Prefer the closest active resident with an actual route to the
		// open end of the ramp. Do not spawn a visitor or move their feet.
		double Best=1.e9;
		const FVector Mark = Craft.NavigatorWaveCm();
		for (AActor* Person : Place.Folk())
		{
			auto* Local = Cast<ASpaceNpc>(Person);
			if (!Local || !Local->DayTripReady() || !Game.CanInviteForFlight(*Local)) { continue; }
			const double Gap = FVector::Dist(Local->FloorPoint(),Mark);
			if (Gap>Best || Gap<580.) { continue; }
			const auto* Resident=Game.Politics().Person(Local->Person());
			if (!Resident || Resident->Spot<0 || Game.Politics().AttitudeTier(*Resident)<ESpaceStanding::Neutral) { continue; }
			if (Place.Directions(Local->FloorPoint(),Mark,&Host,Local).IsEmpty()) { continue; }
			Best=Gap;
			Friend=Local;
		}
		auto* Chosen=Friend.Get();
		if (!Chosen) { return; }
		auto* Resident=Game.Politics().Person(Chosen->Person());
		Resident->CallDay=Game.Economy.Day();
		Resident->CallSeed=Chosen->SpeakerSeed();
		Resident->bCallUpper=Chosen->UpperVoice();
		Resident->CallPort=Place.GetSiteTitle();
		Resident->CallWork=Chosen->Job();
		OldRegard=Resident->Regard;
		OldDay=Resident->LastFlightDay;
		UE_LOG(LogTemp,Display,TEXT("[window-seat-test] %d %s from %s %.1fm"),Chosen->Person(),*Chosen->Name(),*Chosen->Job(),Best*.01);
		Game.OpenLedger();
		if (!Pages.Tab(TEXT("Contacts")) || !Pages.Find(Chosen->Name())) { Failure=TEXT("no contact"); return; }
		Advance(State::Ring);
		return;
	}

	auto* Local=Friend.Get();
	if (!Local || !Local->CanConverse()) { Failure=TEXT("resident unavailable"); return; }
	const int32 Person = Local->Person();
	if (Phase == State::Ring)
	{
		if (Time < .5) { return; }
		Pages.Pick();
		bAnswered = Pages.Page().CallRecipient==Person && Game.ReceivingLine();
		if (!Pages.Find(TEXT("Fancy a flight"))) { Failure=TEXT("no invitation"); return; }
		Advance(State::Offer);
		return;
	}
	if (Phase == State::Offer)
	{
		if (Time < 1.3) { return; }
		Pages.Pick();
		bAccepted = Local->OnDayTrip() && Game.InvitedGuest(Person)==Local && Craft.NavigatorPerson()==Person;
		if (!bAccepted) { Failure=TEXT("invitation declined"); return; }
		Start = Last = Local->FloorPoint();
		Advance(State::Wait);
		return;
	}
	// Include every frame after the invitation. Even when a menu is
	// open a deck or a pedestrian can move between two observations.
	const FVector Floor = Local->FloorPoint();
	const bool bChair = Local->InOtherSeat();
	const bool bDeck = Local->OnFlightDeck();
	const FVector Top = Place.GetActorUpVector();
	const FVector Change = Floor-Last;
	const double ShiftCm = Change.Size();
	if (!bChair && Craft.IsLanded())
	{
		if (ShiftCm>Jump)
		{
			Jump=ShiftCm;
			JumpUpCm=Change.Dot(Top);
			JumpPlanarCm=FVector::VectorPlaneProject(Change,Top).Size();
			JumpPhase=int32(Phase);
			JumpMs=Dt*1000.;
			if (ShiftCm>16.)
			{
				UE_LOG(LogTemp,Display,TEXT("[window-seat-test] stride %d %s deck=%d planar=%.1f vertical=%+.1f dt=%.1f ms pad=%s -> %s m"),
					JumpPhase,*Local->TripStatus(),bDeck,JumpPlanarCm,JumpUpCm,JumpMs,
					*Craft.ToShipM(Last).ToString(),*Craft.ToShipM(Floor).ToString());
			}
		}
		Travel+=ShiftCm;
	}
	Last=Floor;
	if (Phase == State::Wait)
	{
		if (Time < 1.35) { return; }
		if (bPicture && !bAskedPrint)
		{
			if (!Pages.Find(TEXT("What should we bring back"))) { Failure=TEXT("no camera choice"); return; }
			Pages.Pick();
			bAskedPrint = Game.PhotoRequested();
			if (!bAskedPrint || Game.ReleaseShutter()) { Failure=TEXT("camera request or early exposure"); return; }
			Time = 0.;
			return;
		}
		Photo(TEXT("invitation"));
		Pages.Back();
		Pages.Close();
		Advance(State::Answer);
		return;
	}

	const FVector Relative = Craft.ToShipM(Floor);
	const FVector PilotEye = Host.InteractionHeadCm();
	if (Local->OnDayTrip())
	{
		Jaw = FMath::Max(Jaw,double(Local->SpeechShape().X));
		bSpoke |= Local->HasTimedVoice() && Local->SpeechShape().X > .08f;
		if (Craft.NavigatorPerson()!=Person && !Local->WalkingHome()) { Failure=TEXT("lost berth"); return; }
	}
	const USkeletalMeshComponent* Body=Local->BodyMesh();
	const auto* Pose=Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (bChair)
	{
		if (SeatTime < 0.) { SeatTime=Total; }
		if (const auto* Kit = Craft.NavigatorEquipment())
		{
			const auto Activity = Kit->Duty();
			LogMarks = FMath::Max(LogMarks,Activity.Marks);
			PeakReach = FMath::Max(PeakReach,Activity.Reach);
			Meet = FMath::Max(Meet,Activity.Meet);
			if (Body && Activity.Reach>.98 && Craft.IsLanded() && Local->HasVisibleAppearance(.18f) &&
				Body->GetBoneIndex(TEXT("index_03_r"))>=0 && Body->GetBoneIndex(TEXT("index_02_r"))>=0)
			{
				// Measure the actual evaluated skeleton, independent of the IK target.
				const FVector LastJoint=Body->GetSocketLocation(TEXT("index_03_r"));
				const FVector Second=Body->GetSocketLocation(TEXT("index_02_r"));
				const FVector Tip=LastJoint+(LastJoint-Second).GetSafeNormal()*2.3;
				const FVector Offset=Tip-Kit->LogTabCm();
				const double Gap=Offset.Size();
				if (Gap<BestTapCm && Kit->Screen())
				{
					BestTapCm=Gap;
					// Positive lies towards the passenger. A negative reading
					// means the finger has passed through the glass.
					TapDepthCm=Offset.Dot(Kit->Screen()->GetForwardVector());
				}
				++TouchFrames;
				if (TouchFrames==3) { Photo(TEXT("sign_off")); }
			}
		}
		if (Pose && Pose->IsShipErgonomicPoseActive() && Pose->PilotChair.Sitting>.97 &&
			Pose->Bridge.bHasSeatHipTarget)
		{
			bSat=true;
			if (Local->HasVisibleAppearance(.18f) && Craft.IsLanded() && Craft.SpeedMps()<.1)
			{
				const FVector Pelvis=Body->GetSocketLocation(TEXT("pelvis"));
				if (FacePeriod>.5)
				{
					const FVector Gap=Craft.GetActorQuat().UnrotateVector(Pelvis-Pose->Bridge.SeatHipTargetWorldCm);
					const FVector Target(SpaceDayTrip::PelvisForwardCm,0.,SpaceDayTrip::PelvisAboveCm);
					HipFitCm=FMath::Max(HipFitCm,(Gap-Target).Size());
					if (Gap.Size()>HipError) { HipError=Gap.Size(); HipVectorCm=Gap; }
					// The copper grips are fixed to the deployed chair back.
					// Check both segments of both arms against the actual bar
					// surface. Leave the sleeve thickness visible in the result.
					const auto Joint = [&](FName Bone)
					{
						return Craft.GetActorQuat().UnrotateVector(Body->GetSocketLocation(Bone)-Pose->Bridge.SeatHipTargetWorldCm);
					};
					for (int32 I=0; I<2; ++I)
					{
						const FVector Shoulder=Joint(I ? TEXT("upperarm_r") : TEXT("upperarm_l"));
						const FVector Elbow=Joint(I ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
						const FVector Wrist=Joint(I ? TEXT("hand_r") : TEXT("hand_l"));
						const FVector Base(-9.9,I ? 33. : -33.,79.3-48.);
						const FVector End=Base+FVector(0.,0.,106.4-79.3);
						for (const FVector& JointAt : {Shoulder,Wrist})
						{
							FVector OnArm, OnBar;
							FMath::SegmentDistToSegmentSafe(JointAt,Elbow,Base,End,OnArm,OnBar);
							ArmToHandleCm=FMath::Min(ArmToHandleCm,FVector::Dist(OnArm,OnBar)-1.77);
						}
					}
					++HipFrames;
				}
				FacePeriod+=Dt;
			}
		}
	}
	const auto AimAt = [&](const FVector& From,const FVector& To,float FoV)
	{
		Camera.SetActorLocationAndRotation(From,FRotationMatrix::MakeFromXZ(To-From,Top).ToQuat());
		Camera.GetCameraComponent()->SetFieldOfView(FoV);
		if (!bObserve) { bObserve=true; Controller->SetViewTarget(&Camera); }
	};
	if (Phase==State::Answer)
	{
		ASpaceCharacter::FCommands Look;
		const FVector Facing=FVector::VectorPlaneProject(Host.LookDirection(),Top).GetSafeNormal();
		const FVector Ray=Local->TalkPoint()-Top*38.-PilotEye;
		Look.YawRad=FMath::Clamp(FMath::Atan2(Ray.Dot(Top.Cross(Facing)),Ray.Dot(Facing)), -3.4*Dt,3.4*Dt);
		Look.PitchRad=FMath::Clamp(FMath::Asin(FMath::Clamp(Ray.GetSafeNormal().Dot(Top),-1.,1.))-Host.LookPitchRad(), -2.*Dt,2.*Dt);
		Host.Script=Look;
		if (!Local->OnDayTrip() || Local->WalkingHome()) { Failure=TEXT("did not reach ramp"); return; }
		if (!Local->WaitingByRamp()) { Alone=0.; return; }
		if (RampTime < 0.) { RampTime=Total; }
		Alone+=Dt;
		if (Body && Body->GetBoneIndex(TEXT("hand_r"))>=0)
		{
			const double Palm=(Body->GetSocketLocation(TEXT("hand_r"))-Body->GetSocketLocation(TEXT("upperarm_r"))).Dot(Top);
			Wave=FMath::Max(Wave,Palm);
		}
		if (Alone>.94 && !bRaised) { Photo(TEXT("wave")); bRaised=true; }
		if (Alone<2.38) { return; }
		if (bFly)
		{
			// Pilot fixture uses the same seating path as cockpit test 05.
			// The guest never moves by fixture or by a camera correction.
			Host.StandAt(Craft.FromShipM(Craft.StandBySeatM()+FVector(0.,0.,1.)));
			Craft.SeatPilot(&Host);
			Controller->Possess(&Craft);
			Controller->SetViewTarget(&Craft);
		}
		else
		{
			Game.OpenLedger();
			if (!Pages.Tab(TEXT("Contacts")) || !Pages.Find(Local->Name())) { Failure=TEXT("contact not listed"); return; }
			Pages.Pick();
			if (!Pages.Find(TEXT("Come aboard"))) { Failure=TEXT("no boarding option"); return; }
			Pages.Pick();
			Pages.Back();
			Pages.Close();
		}
		Advance(State::Ramp);
		return;
	}
	// Survey angles are for the unpiloted walkthrough only. Use the
	// actual pilot camera for the entire flight and departure.
	auto WalkLens = [&](bool bReturning)
	{
		const FVector Look = Local->TalkPoint()-Top*65.;
		if (Relative.X < -6.4)
		{
			const float Fov = static_cast<float>(78.-12.*FMath::SmoothStep(-12.,-9.,Relative.X));
			AimAt(Craft.FromShipM(FVector(-13.95,-1.37,.57)),Look,Fov);
		}
		else
		{
			const float Fov = static_cast<float>(61.+17.*FMath::SmoothStep(-2.5,-.8,Relative.X));
			const FVector At = bReturning && Relative.X < -1.2 ? FVector(-6.82,-.16,1.38) : FVector(1.28,-.13,1.386);
			AimAt(Craft.FromShipM(At),Look,Fov);
		}
	};
	ASpaceShip::FCommands Fly;
	const bool bWatch = bFly && (Phase==State::Chair || Phase==State::Ramp || Phase==State::Leave ||
		(Phase==State::Brake && !bPicture && Time<3.));
	if (bWatch)
	{
		Fly.bLook=true;
		Fly.Look=Craft.NavigatorLookRad()*(FMath::SmoothStep(0.,.72,Glance+Dt)-FMath::SmoothStep(0.,.72,Glance));
		Glance+=Dt;
		if (bChair && Controller->PlayerCameraManager)
		{
			const FVector At=Controller->PlayerCameraManager->GetCameraLocation();
			const FVector Gaze=Controller->PlayerCameraManager->GetCameraRotation().Vector();
			bEyeline|=Gaze.Dot((Local->TalkPoint()-At).GetSafeNormal())>.9 && Local->HasVisibleAppearance(.18f);
		}
	}
	else { Glance=0.; }
	if (bPortrait && Phase==State::Brake && Time<7.5) { Fly.bGlancePort = true; }
	Craft.Script=Fly;
	if (Phase==State::Ramp)
	{
		if (!bFly && Relative.X<=-.8) { WalkLens(false); }
		if (!bDeck && Time>6.) { Failure=TEXT("guest left before ramp"); return; }
		if (bDeck && !bInAisle && Relative.X>-6.4)
		{
			Photo(TEXT("boarding"));
			bInAisle=true;
		}
		if (bDeck && bRecall && Relative.X>-2.7 && !bAsked)
		{
			Game.OpenLedger();
			if (!Pages.Tab(TEXT("Contacts")) || !Pages.Find(Local->Name())) { Failure=TEXT("no line on ramp"); return; }
			Pages.Pick();
			if (!Pages.Find(TEXT("Let's go another"))) { Failure=TEXT("no recall option"); return; }
			Pages.Pick();
			bAsked=true;
			Pages.Back();
			Pages.Close();
			Advance(State::Back);
			return;
		}
		if (!bFly && bDeck && Relative.X>-.8)
		{
			// The communications partition blocks the old angle at the
			// pressure door. Hold the cut on each side of the threshold.
			const bool bDoor = Relative.X > 3.3;
			const FVector Lens = bDoor ? FVector(6.64,.21,1.49) : FVector(4.49,.107,1.53);
			AimAt(Craft.FromShipM(Lens),Local->TalkPoint()-Top*39.,bDoor ? 76.f : 67.f);
			if (Relative.X>1.12 && !bEntered) { Photo(TEXT("aisle")); bEntered=true; }
		}
		if (bChair || (bDeck && Relative.X>4.95)) { Advance(State::Chair); }
		return;
	}

	if (Phase==State::Chair)
	{
		if (!bFly)
		{
			const bool bSet = Craft.NavigatorSeated(Person) && !Craft.NavigatorInAisle();
			// Keep the moving turn outside the near plane. The standing
			// shoulder swings through X 5.66 while approaching the cushion.
			const FVector Lens = bSet ? FVector(6.68,.15,1.37) : FVector(6.64,.21,1.49);
			AimAt(Craft.FromShipM(Lens),Local->TalkPoint()-Top*(bSet ? 24. : 32.),bSet ? 68.f : 83.f);
		}
		if (!bCaught && Pose && Pose->PilotChair.Weight>.12f && Pose->PilotChair.Sitting>.25f)
		{
			bCaught=true;
			Photo(TEXT("sitting"));
		}
		if (Time>17.) { Failure=TEXT("chair did not settle"); return; }
		if (!bChair || !bSat) { return; }
		if (!bLogged && FacePeriod>.68) { Photo(TEXT("other_seat")); bLogged=true; }
		if (Time<6.8 || !bLogged || Total-SeatTime<3.6) { return; }
		if (bFly)
		{
			Craft.SetRamp(false);
			Advance(State::Taxi);
		}
		else
		{
			Game.OpenLedger();
			if (!Pages.Tab(TEXT("Contacts")) || !Pages.Find(Local->Name())) { Failure=TEXT("no seated contact"); return; }
			Pages.Pick();
			if (!Pages.Find(TEXT("Ready to head"))) { Failure=TEXT("no release"); return; }
			Pages.Pick();
			Pages.Back();
			Pages.Close();
			Advance(State::Leave);
		}
		return;
	}
	if (Phase==State::Taxi)
	{
		if (Craft.IsRampShut() && Time>.6) { Advance(State::Up); }
		else if (Time>10.) { Failure=TEXT("ramp not shut"); }
		return;
	}
	if (Phase==State::Up)
	{
		Fly.Up=1.;
		if (Time>2.6) { Advance(State::Brake); }
		if (Time>1.4 && Craft.IsLanded()) { Failure=TEXT("departure still held"); }
	}
	if (!Craft.IsLanded() && bFly)
	{
		bLifted=true;
		Lift=FMath::Max(Lift,Craft.AltitudeM());
		if (!bChair || !Craft.NavigatorSeated(Person)) { Failure=TEXT("lost passenger in flight"); return; }
	}
	if (Phase==State::Brake)
	{
		Fly.Up=0.;
		Fly.bBrake=true;
		if (!bEntered && Time>1.73) { Photo(TEXT("airborne")); bEntered=true; }
		if (bPicture && Time>2. && !bExposed)
		{
			bExposed=Game.ReleaseShutter();
			if (bExposed && Game.ReleaseShutter()) { Failure=TEXT("double shutter"); return; }
			if (!bExposed && Time>7.) { Failure=TEXT("missed exposure"); return; }
		}
		if (Time>(bPicture ? 11. : 6.) && !bLanding)
		{
			Craft.RequestLanding();
			bLanding=true;
			Advance(State::Land);
		}
	}
	if (Phase==State::Land)
	{
		if (!Craft.IsLanded() && !Craft.IsAutoLanding() && Time>=1.5 && !bAsked)
		{
			Fly.bAutoLand=true;
			bAsked=true;
		}
		if (Craft.IsLanded())
		{
			if (Game.DockedPlace()!=Local->HomePlace()) { Failure=TEXT("landed outside port"); return; }
			Craft.SetRamp(true);
			Photo(TEXT("return"));
			Advance(State::Leave);
		}
		else if (Time>60.) { Failure=TEXT("could not land"); }
	}
	Craft.Script=Fly;
	if (Phase==State::Leave)
	{
		if (!bChair && !bFly)
		{
			if (Relative.X>2.) { AimAt(Craft.FromShipM(FVector(.477,-.178,1.496)), Local->TalkPoint()-Top*44.,69.f); }
			else if (Relative.X>-.8) { AimAt(Craft.FromShipM(FVector(4.49,.107,1.53)),Local->TalkPoint()-Top*47.,64.f); }
			else { WalkLens(true); }
		}
		if (Time>55.) { Failure=TEXT("still aboard"); return; }
		if (Local->WalkingHome()) { Photo(TEXT("clear")); Advance(State::Back); }
	}
	if (Phase==State::Back)
	{
		if (Time>135.) { Failure=TEXT("missed walk home"); return; }
		if (bRecall && bDeck) { WalkLens(true); }
		if (!bDeck && !bFly)
		{
			AimAt(Craft.FromShipM(FVector(-11.,-3.2,.55)),Floor+Top*100.,69.f);
		}
		if (Local->OnDayTrip()) { return; }
		ReturnGap=FVector::Distance(Start,Floor);
		bLetGo=Craft.NavigatorPerson()==INDEX_NONE && !Local->OnFlightDeck() && !Local->IsSeated();
		const auto* Before=Game.Politics().Person(Person);
		if (!Before) { Failure=TEXT("lost contact"); return; }
		auto Copy=MakeUnique<FSpaceFactions>();
		Copy->Load(Game.Politics().Save());
		const int32 Expected=bFly && OldDay < Game.Economy.Day() ? FMath::Min(50,OldRegard+3) : OldRegard;
		for (const auto& After: Copy->People())
		{
			if (After.Spot==Before->Spot && After.Place==Before->Place && After.Name==Before->Name &&
				After.Regard==Expected && After.CallSeed==Before->CallSeed &&
				After.LastFlightDay==(bFly ? Game.Economy.Day() : OldDay) &&
				After.HighestFlightM==Before->HighestFlightM)
			{
				bSaved=true;
				if (bPicture)
				{
					const auto& Saved = After.FlightPrint;
					const auto Original = Before->FlightPrint;
					if (!Original || !Saved || Original->Jpeg!=Saved->Jpeg || Original->View!=Saved->View ||
						Saved->HeightM!=Original->HeightM || Saved->HeightM>After.HighestFlightM ||
						Saved->Day!=Game.Economy.Day() ||
						Saved->View!=(bPortrait ? SpaceTripCamera::EView::Cabin : SpaceTripCamera::EView::Town))
					{
						Failure=TEXT("missing or changed print");
						return;
					}
					PrintBytes=Saved->Jpeg.Num();
					UTexture2D* Developed = Saved->Develop();
					if (!Developed || Developed->GetSizeX()<256 || Developed->GetSizeY()<144 || PrintBytes<1200)
					{
						Failure=TEXT("print not readable");
						return;
					}
					auto Damaged=Saved->Save();
					Damaged->SetStringField(TEXT("jpg"),TEXT("ZGFtYWdlZA=="));
					if (FSpaceFlightMemory::Load(Damaged)) { Failure=TEXT("invalid print restored"); return; }
				}
				break;
			}
		}
		if (bPicture)
		{
			Game.OpenLedger();
			if (!Pages.Tab(TEXT("Contacts")) || !Pages.Find(Local->Name())) { Failure=TEXT("lost album contact"); return; }
			Pages.Pick();
			if (!Pages.Find(TEXT("Show me the picture"))) { Failure=TEXT("no album link"); return; }
			PrintTime=Total;
			Advance(State::ShowPrint);
			return;
		}
		Advance(State::Complete);
	}
	if (Phase==State::ShowPrint)
	{
		if (Time<1.7) { return; }
		if (!bAlbum)
		{
			Pages.Pick();
			bAlbum=Pages.Page().CallRecipient==Person && Pages.Page().Art &&
				Pages.Page().Subtitle.Contains(TEXT("FLIGHT ALBUM")) && Pages.Find(TEXT("Back to our call"));
			if (!bAlbum) { Failure=TEXT("album not opened"); return; }
		}
		if (Time>6.) { Photo(TEXT("album")); Advance(State::Complete); }
	}
}

bool FSpaceFlightVisit::Result(FString& Note,int32 Id) const
{
	Note = FString::Printf(TEXT("phase %d  contact %d/%d  jaw %.2f  hand %+.1f cm  ramp %d  pose %d  hip %.1f cm  view %d  lift %.1fm  seat free %d  walk %.1f m  jump %.1f cm  home %.1f cm  memory %d  %s"),
		int(Phase),bAnswered,bAccepted,Jaw,Wave,bInAisle,bSat,HipError,bEyeline,Lift,bLetGo,Travel*.01,Jump,ReturnGap,bSaved,*Failure);
	if (Id!=218)
	{
		Note+=FString::Printf(TEXT("  hip XYZ %+.1f/%+.1f/%+.1f cm  fit %.1f cm (%d frames)  arm to handle %.1f cm"),
			HipVectorCm.X,HipVectorCm.Y,HipVectorCm.Z,HipFitCm,HipFrames,HipFrames>0 ? ArmToHandleCm : -1.);
		Note+=FString::Printf(TEXT("  log %d  reach %.2f  meet %.2f  fingertip %.2f cm normal %+.2f cm (%d frames)"),
			LogMarks,PeakReach,Meet,TouchFrames>0 ? BestTapCm : -1.,TapDepthCm,TouchFrames);
	}
	Note+=FString::Printf(TEXT("  max step phase %d horizontal %.1f vertical %+.1f cm in %.1f ms"),
		JumpPhase,JumpPlanarCm,JumpUpCm,JumpMs);
	if (Id==284 || Id==285)
	{
		Note+=FString::Printf(TEXT("  album %d  bytes %d"),bAlbum,PrintBytes);
		if (!bAskedPrint || !bExposed || !bAlbum) { return false; }
	}
	return Failure.IsEmpty() && Phase==EPhase::Complete && bAnswered && bAccepted && bSpoke && Wave>5. &&
		bInAisle && bLetGo && Travel>850. && Jump<51. && ReturnGap<67. && bSaved &&
		(Id==218 ? !bSat && bAsked : bSat && bLogged && HipFrames>0 && HipError<17.) &&
		((Id!=217 && Id!=284 && Id!=285) || (bLifted && bEyeline));
}
