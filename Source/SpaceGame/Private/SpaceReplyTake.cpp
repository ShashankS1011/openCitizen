#include "SpaceReplyTake.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMetaHuman.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

bool FSpaceReplyTake::Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& At, FVector& Facing, ASpaceNpc* Bench)
{
	*this={};
	Stage=Id;
	if (Id==317)
	{
		if (!Bench || Bench->Person()<0 || !Bench->CanConverse()) { return false; }
		Resident=Bench;
	}
	double Best = 1.e9;
	for (AActor* Actor : Site.Folk())
	{
		if (Id==317) { break; }
		auto* Person = Cast<ASpaceNpc>(Actor);
		if (!Person || !Person->CanConverse() || Person->Person()<0 || Person->IsFighter() ||
			Person->IsStreetcarDriver() || Person->OnDayTrip() || Person->Leading() ||
			(!Person->GetActiveHeldPropId().IsNone() && !(Hands(Stage) && Person->CanOfferLeftHand()))
			|| (Person->IsArrivedAtSmartSlot() && !(Hands(Stage) && (Person->IsSeated() || Person->IsWorkingTill())))) { continue; }
		const FString& Trade = Person->Trade();
		if (Stage==314 && Trade!=TEXT("dock_master")) { continue; }
		if (Stage==315 && Trade!=TEXT("mechanic")) { continue; }
		if (Stage!=314 && Stage!=315 && (Trade==TEXT("bartender") || Trade==TEXT("barista") || Trade==TEXT("mechanic") ||
			Trade==TEXT("dock_master") || Trade==TEXT("trader"))) { continue; }
		// Use an ordinary free resident with a clear approach. Vary cast
		// across takes, with a seated listener preferred for the replay.
		const bool Seat = Person->IsSeated();
		const double Cost = (Seat!=(Stage==283 || Stage==317) ? 370. : 0.) + (Person->UpperVoice()!=(Stage%2==1) ? 90. : 0.)
			+ (Person->IsCalmAndStationary() ? 0. : 200.) + (Person->SpeakerSeed()^(Id*173u))%47u;
		FVector Stand;
		if (Cost>=Best || !Person->FindTalkApproach(&Walker,Stand)) { continue; }
		Resident=Person;
		At=Stand;
		Facing=(Person->FloorPoint()-Stand).GetSafeNormal();
		Best=Cost;
	}
	Csv=TEXT("time,dt,turn,voice_time,speaking,jaw,brow,glance,free,gesture,weight,eye_x,eye_y,")
		TEXT("left_x,left_y,right_x,right_y,left_cm,right_cm\n");
	if (Hands(Id))
	{
		Walker.Equip(ESpaceItem::Hands);
		Csv=TEXT("time,dt,turn,round,phase,played,seconds,us,them,my_x,my_y,npc_x,npc_y,")
			TEXT("my_index,my_ring,npc_index,npc_ring,both,apart_cm\n");
	}
	if (auto* Person = Resident.Get()) { Person->ReadyForCloseup(true); return true; }
	return false;
}

void FSpaceReplyTake::Greet(ASpaceCharacter& Walker, double Dt)
{
	Aiming+=Dt;
	auto* Person = Resident.Get();
	ASpaceCharacter::FCommands Look;
	if (Person && !Person->InDialogue() && Person->HasVisibleAppearance())
	{
		const FVector Up = Walker.GetActorUpVector();
		const FVector Front = FVector::VectorPlaneProject(Walker.LookDirection(),Up).GetSafeNormal();
		const FVector Ray = (Person->TalkPoint()-Walker.InteractionHeadCm()).GetSafeNormal();
		const double Yaw = FMath::Atan2(Ray.Dot(Up.Cross(Front)),Ray.Dot(Front));
		const double Pitch = FMath::Asin(FMath::Clamp(Ray.Dot(Up),-1.,1.));
		Look.YawRad=FMath::Clamp(Yaw,-Dt*3.,Dt*3.);
		Look.PitchRad=FMath::Clamp(Pitch-Walker.LookPitchRad(),-Dt*3.,Dt*3.);
		if (Aiming>.30 && Aiming-UsedAt>.40 && Walker.IsFocusingOn(Person) && FMath::Abs(Yaw)<.12)
		{
			Look.bUse=true;
			UsedAt=Aiming;
		}
	}
	Walker.Script=Look;
}

void FSpaceReplyTake::Step(ASpaceGameMode& Game, ASpaceCharacter& Walker, double Dt, const FString& Folder)
{
	if (Done()) { return; }
	if (Hands(Stage)) { Play(Game,Walker,Dt,Folder); return; }
	auto* Person = Resident.Get();
	auto& Menu = Game.Menu();
	Time+=Dt;
	Since+=Dt;
	if (Person && !Turn && !Person->InDialogue() && Time<1.4)
	{
		Greet(Walker,Dt);
		return;
	}
	Walker.Script=ASpaceCharacter::FCommands();
	if (!Person || !Person->InDialogue() || Menu.Page().SpokenLine.IsEmpty())
	{
		Reason=TEXT("lost the speaker");
		return;
	}
	auto* Mesh = Person->BodyMesh();
	const auto* Pose = Mesh ? Cast<USpaceAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
	auto* PC = Cast<APlayerController>(Walker.GetController());
	if (!Pose || !PC || !PC->PlayerCameraManager || !Person->HasVisibleAppearance())
	{
		if (Time>2.) { Reason=TEXT("speaker or lens unavailable"); }
		return;
	}
	if (!Turn)
	{
		if (Time<.25) { return; }
		if (!Menu.Find(TEXT("What keeps you here?"))) { Reason=TEXT("missing story choice"); return; }
		Menu.Pick();
		Turn=1;
		Since=0.;
		return;
	}
	const auto& B = Pose->Bridge;
	const auto& Cue = B.SpeechCue;
	const auto& Overlay = Pose->UpperBodySample;
	const auto* Lens = PC->PlayerCameraManager.Get();
	const FQuat View = Lens->GetCameraRotation().Quaternion();
	const double Slope = FMath::Tan(FMath::DegreesToRadians(.5*Lens->GetFOVAngle()));
	const auto Screen = [&](const FVector& Point)
	{
		const FVector P = View.UnrotateVector(Point-Lens->GetCameraLocation());
		const double Width = FMath::Max(1.,P.X*Slope);
		return FVector2D(.5+.5*P.Y/Width, .5-(8./9.)*P.Z/Width);
	};
	FVector Eyes = Mesh->GetSocketLocation(TEXT("head")) + Person->GetActorUpVector()*6.;
	const auto* Face = SpaceMetaHuman::FindFaceComponent(Person);
	if (Face && Face->GetBoneIndex(TEXT("FACIAL_L_Eye"))>=0 && Face->GetBoneIndex(TEXT("FACIAL_R_Eye"))>=0)
	{
		const FVector Mid = .5*(Face->GetSocketLocation(TEXT("FACIAL_L_Eye")) + Face->GetSocketLocation(TEXT("FACIAL_R_Eye")));
		if (FVector::DistSquared(Mid,Eyes)<16.*16.) { Eyes=Mid; }
	}
	const auto Eye = Screen(Eyes);
	EyeY+=Eye.Y;
	FVector2D Palm[2];
	double Dist[2]{};
	bool Readable = false;
	for (int32 I=0; I<2; ++I)
	{
		Palm[I]=Screen(Mesh->GetSocketLocation(I ? TEXT("middle_01_r") : TEXT("middle_01_l")));
		const FVector Here = Mesh->GetSocketTransform(I ? TEXT("hand_r") : TEXT("hand_l"),RTS_Component).GetLocation();
		Dist[I]=Samples ? FVector::Distance(Wrist[I],Here) : 0.;
		Wrist[I]=Here;
		PeakJump=FMath::Max(PeakJump,Dist[I]);
		Travel+=Dist[I];
		if (Palm[I].X>.045 && Palm[I].X<.555 && Palm[I].Y>.10 && Palm[I].Y<.70) { Readable=true; }
	}
	++Samples;
	Csv+=FString::Printf(TEXT("%.4f,%.4f,%d,%.4f,%d,%.3f,%.3f,%.3f,%d,%d,%.3f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f\n"),
		Time,Dt,Turn,B.ReplyTime,B.bIsSpeaking,B.Articulation.X,Cue.Brow,Cue.Glance,Cue.bHandsFree,
		static_cast<int32>(Overlay.Hands),Overlay.Weight,Eye.X,Eye.Y,Palm[0].X,Palm[0].Y,Palm[1].X,Palm[1].Y,Dist[0],Dist[1]);
	PeakJaw=FMath::Max(PeakJaw,static_cast<double>(B.Articulation.X));
	PeakBrow=FMath::Max(PeakBrow,static_cast<double>(Cue.Brow));
	Timed |= Person->HasTimedVoice() && B.bIsSpeaking;
	Direct |= Cue.bAddressed && B.bSpeakingToPlayer;
	if (Since>.12 && B.bIsSpeaking)
	{
		SawSpeech=true;
		if (Turn==1) { FirstSide=Cue.bLeadRight; }
		else { Boundary |= Cue.bAddressed && (Stage==283 ? Cue.bLeadRight==FirstSide : Cue.bLeadRight!=FirstSide); }
	}
	if (Overlay.bSpeakingGesture && Overlay.Weight>.4f && Cue.bHandsFree)
	{
		Gesture=true;
		++Raised;
		Highest=FMath::Min(Highest,FMath::Min(Palm[0].Y,Palm[1].Y));
		if (Readable)
		{
			++Visible;
			VisibleSec+=FMath::Min(.10,Dt);
			if (!Captured && Overlay.Weight>.72f && !FScreenshotRequest::IsScreenshotRequested())
			{
				const FString Path = Folder / FString::Printf(TEXT("reply_%d_%d.png"),Stage,Turn);
				FScreenshotRequest::RequestScreenshot(Path,true,false);
				Captured=true;
			}
		}
	}
	if (Turn==1 && Stage!=280)
	{
		if (Stage==281 && (!SawSpeech || !B.bIsSpeaking || (Overlay.Weight<.58f && Since<1.25))) { return; }
		if (Stage==282)
		{
			if (!SawSpeech || B.bIsSpeaking) { return; }
			Waiting+=Dt;
			Listening=FMath::Max(Listening,static_cast<double>(FMath::Abs(Cue.Roll)+FMath::Abs(Cue.Pitch)));
			if (Waiting<3.45) { return; }
		}
		if (Stage==283)
		{
			if (Since<2.2) { return; }
			const int32 Before = Menu.Exchanges();
			const FString Words = Menu.Page().SpokenLine;
			Choice = Menu.RepeatReply() && Menu.Exchanges()==Before && Menu.Page().SpokenLine==Words;
		}
		else { Choice=Menu.PickResponse(Stage==281 ? 0 : 1); }
		if (!Choice) { Reason=TEXT("reply control unavailable"); return; }
		Turn=2;
		Since=0.;
		Captured=false;
		SawSpeech=false;
	}
	// The voices have different durations. Finish the last line and let
	// the face return to listening, including on interruption or replay.
	Settled = SawSpeech && !B.bIsSpeaking ? Settled+Dt : 0.;
	if (Since>(Stage==280 ? 4.6 : 3.45) && Settled>.52) { Finished=true; }
}

bool FSpaceReplyTake::Report(const FString& Folder,FString& Note) const
{
	const FString File = Folder / FString::Printf(TEXT("reply_%d.csv"), Stage);
	const bool Saved = FFileHelper::SaveStringToFile(Csv,*File,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	const auto* Person = Resident.Get();
	if (Hands(Stage))
	{
		const bool Pass=Person && Finished && Reason.IsEmpty() && Saved && Timed && (Stage!=317 || AtBench) && (Stage==318 ?
			Stopped : (Completed==(Stage==319?2:1) && Reveals>=2 && BothSec>.39 &&
				MyShape>=2 && TheirShape>=2 && Closest>=9.));
		Note=FString::Printf(TEXT("played=%d %s phase=%d done=%d throws=%d voiced=%d shapes=%d/%d ")
			TEXT("visible=%.2fs nearest=%.1fcm ended=%d left=%d seated=%d %s"),Pass,Person ? *Person->Name() : TEXT("nobody"),
			Turn,Completed,Reveals,Timed,MyShape,TheirShape,BothSec,Closest,Stopped,UsedLeft,AtBench,*Reason);
		return Pass;
	}
	const double Eye = Samples ? EyeY/Samples : 0.;
	const bool Pass = Person && Finished && Reason.IsEmpty() && Saved && Timed && Direct && SawSpeech &&
		Gesture && Raised>=3 && VisibleSec>=.08 && PeakBrow>.09 && PeakJaw>.26 && Eye>.13 && Eye<.39 &&
		(Stage==280 || (Choice && Boundary)) && (Stage!=282 || Listening>.02);
	Note = FString::Printf(TEXT("delivery=%d %s turn=%d voice=%d direct=%d jaw=%.2f brow=%.2f ")
		TEXT("eyes=%.2f palm=%.2f visible=%d/%d %.2fs wrist=%.1fcm jump=%.1fcm changed=%d wait=%.2f %s"),
		Pass,Person ? *Person->Name() : TEXT("no resident"),Turn,Timed,Direct,PeakJaw,PeakBrow,Eye,Highest,
		Visible,Raised,VisibleSec,Travel,PeakJump,Boundary,Waiting,*Reason);
	return Pass;
}

// Exercise the real menu and project individual fingers through the live
// pilot lens. The test can choose either outcome for branch coverage. The
// resident's sign was committed before any of the input is sent.
void FSpaceReplyTake::Play(ASpaceGameMode& Game,ASpaceCharacter& Walker,double Dt,const FString& Folder)
{
	using namespace SpaceHandGame;
	auto* Person=Resident.Get();
	auto& Menu=Game.Menu();
	const auto& Session=Game.Dialogue.Hands;
	Time+=Dt;
	Since+=Dt;
	if (Person && !Turn && !Person->InDialogue() && Time<1.5) { Greet(Walker,Dt); return; }
	Walker.Script=ASpaceCharacter::FCommands();
	if (!Person) { Reason=TEXT("resident left"); return; }
	const auto* Contact=Game.Factions.Person(Person->Person());
	if (!Contact) { Reason=TEXT("contact unavailable"); return; }
	const auto* Remote=Person->BodyMesh();
	const auto* Local=Walker.GetMesh();
	const auto* Pose=Remote ? Cast<USpaceAnimInstance>(Remote->GetAnimInstance()) : nullptr;
	const auto* Body=Local ? Cast<USpaceAnimInstance>(Local->GetAnimInstance()) : nullptr;
	const auto* PC=Cast<APlayerController>(Walker.GetController());
	if (!Pose || !Body || !PC || !PC->PlayerCameraManager)
	{
		if (Time>2.) { Reason=TEXT("cast or lens unavailable"); }
		return;
	}
	if (Stopped)
	{
		if (Since>.61)
		{
			Finished=!Person->InDialogue() && !Session.Active() && !Pose->Bridge.RoundHand.Active &&
				!Body->Bridge.RoundHand.Active && !Menu.IsOpen() && Contact->Questions.Played==OldGames;
			if (!Finished) { Reason=TEXT("cancel left the pose or conversation active"); }
		}
		return;
	}
	if (!Person->InDialogue() || Menu.Page().SpokenLine.IsEmpty()) { Reason=TEXT("lost the speaker"); return; }
	auto Choose=[&](const TCHAR* Words)
	{
		if (!Menu.Find(Words)) { Reason=FString(TEXT("missing choice "))+Words; return false; }
		Menu.Pick();
		Since=0.;
		return true;
	};
	if (Turn==0)
	{
		if (Time<.32) { return; }
		OldGames=Contact->Questions.Played;
		OldRegard=Contact->Regard;
		Expected=Contact->Questions.Day<Game.Economy.Day() && OldGames<1000000 ? FMath::Min(50,OldRegard+2) : OldRegard;
		if (Choose(TEXT("What keeps you here?"))) { Turn=1; }
		return;
	}
	if (Turn==1)
	{
		if (Since>.75 && Choose(TEXT("Rock, paper, scissors"))) { Turn=2; }
		return;
	}
	const FThrow& Their=Pose->Bridge.RoundHand;
	const FThrow& My=Body->Bridge.RoundHand;
	Timed|=Person->HasTimedVoice() && Pose->Bridge.bIsSpeaking;
	if (Session.Phase==EPhase::Choose)
	{
		if (Since<(Session.Rounds==0?2.65:3.55)) { return; }
		int32 Sign=(Stage+Session.Rounds)%3;
		if (Stage==314 || Stage==317 || Stage==319) { Sign=(int(Session.Theirs)+1)%3; }
		if (Stage==315) { Sign=(int(Session.Theirs)+2)%3; }
		if (Stage==316 && !Session.Rounds) { Sign=int(Session.Theirs); }
		if (!Menu.PickResponse(Sign)) { Reason=TEXT("could not choose sign"); return; }
		++Turn;
		Since=0.;
		Captured=false;
		return;
	}
	if (Session.Phase==EPhase::Count)
	{
		if (Menu.PickResponse(0)) { Reason=TEXT("chose again mid throw"); return; }
		if (Stage==318 && Since>.78)
		{
			Menu.Close();
			Stopped=true;
			Since=0.;
			return;
		}
		if (!My.Active || !Their.Active) { return; }
		if (My.Left!=Their.Left || Their.Left!=Session.Left) { Reason=TEXT("changed sides mid-throw"); return; }
		UsedLeft |= Their.Left;
		const auto* Lens=PC->PlayerCameraManager.Get();
		const FQuat View=Lens->GetCameraRotation().Quaternion();
		const double Slope=FMath::Tan(FMath::DegreesToRadians(.5*Lens->GetFOVAngle()));
		auto Project=[&](const FVector& Point)
		{
			const FVector P=View.UnrotateVector(Point-Lens->GetCameraLocation());
			const double W=FMath::Max(1.,P.X*Slope);
			return FVector2D(.5+.5*P.Y/W,.5-(8./9.)*P.Z/W);
		};
		const auto Middle=[&](const USkeletalMeshComponent* Mesh)
		{
			return Mesh->GetSocketLocation(Session.Left ? TEXT("middle_01_l") : TEXT("middle_01_r"));
		};
		const auto Shape=[&](const USkeletalMeshComponent* Mesh,const TCHAR* A,const TCHAR* B,const TCHAR* C)
		{
			const FVector Wrist=Mesh->GetSocketLocation(Session.Left ? TEXT("hand_l") : TEXT("hand_r"));
			const FVector Base=Mesh->GetSocketLocation(A),Joint=Mesh->GetSocketLocation(B),Tip=Mesh->GetSocketLocation(C);
			return (Base-Wrist).GetSafeNormal().Dot((Tip-Joint).GetSafeNormal());
		};
		const auto Seen=[](const FVector2D& UV)
		{
			return UV.X>.025 && UV.Y>.025 && UV.X<.975 && UV.Y<.88;
		};
		const FVector2D A=Project(Middle(Local)),B=Project(Middle(Remote));
		const bool Both=Seen(A) && Seen(B);
		const double Gap=FVector::Dist(Middle(Local),Middle(Remote));
		const auto Curl=[&](const USkeletalMeshComponent* Mesh,bool Index)
		{
			if (Session.Left)
			{
				return Index ? Shape(Mesh,TEXT("index_01_l"),TEXT("index_02_l"),TEXT("index_03_l"))
					: Shape(Mesh,TEXT("ring_01_l"),TEXT("ring_02_l"),TEXT("ring_03_l"));
			}
			return Index ? Shape(Mesh,TEXT("index_01_r"),TEXT("index_02_r"),TEXT("index_03_r"))
				: Shape(Mesh,TEXT("ring_01_r"),TEXT("ring_02_r"),TEXT("ring_03_r"));
		};
		const double L1=Curl(Local,true),L3=Curl(Local,false),R1=Curl(Remote,true),R3=Curl(Remote,false);
		Csv+=FString::Printf(TEXT("%.4f,%.4f,%d,%d,%d,%d,%.4f,%d,%d,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f,%d,%.2f\n"),
			Time,Dt,Turn,Session.Rounds,int(Session.Phase),Completed,Their.Seconds,int(My.Sign),int(Their.Sign),
			A.X,A.Y,B.X,B.Y,L1,L3,R1,R3,Both,Gap);
		if (Their.Seconds>=1.746 && Their.Seconds<2.45 && My.Seconds>=1.71)
		{
			AtBench |= Person->IsSeated();
			Closest=FMath::Min(Closest,Gap);
			BothSec+=Both ? FMath::Min(.1,Dt) : 0.;
			const auto ShapeMatches=[](ESign Sign,double Index,double Ring)
			{
				if (Sign==ESign::Rock) { return Index<-.22 && Ring<-.22; }
				return Index>.60 && (Sign==ESign::Scissors ? Ring<-.22 : Ring>.60);
			};
			MyShape+=ShapeMatches(My.Sign,L1,L3);
			TheirShape+=ShapeMatches(Their.Sign,R1,R3);
			if (LastRound!=Turn) { ++Reveals; LastRound=Turn; }
			if (!Captured && Their.Seconds>=1.99 && !FScreenshotRequest::IsScreenshotRequested())
			{
				const auto File=Folder / FString::Printf(TEXT("throw_%d_%d.png"),Stage,Reveals);
				FScreenshotRequest::RequestScreenshot(File,true,false);
				Captured=true;
			}
		}
		return;
	}
	if (Session.Phase==EPhase::Answer || Session.Phase==EPhase::Ask)
	{
		if (Since<5.17) { return; }
		const int32 Row=Session.Phase==EPhase::Answer ? Stage%3 : (Stage+Completed)%2;
		if (!Menu.PickResponse(Row)) { Reason=TEXT("missing personal exchange"); return; }
		if (Session.Phase!=EPhase::Finished || !Contact->Questions.Valid()
			|| Contact->Questions.Played!=OldGames+Completed+1 || Contact->Regard!=Expected)
		{
			Reason=TEXT("incorrect daily credit or memory"); return;
		}
		++Completed;
		Since=0.;
		return;
	}
	if (Session.Phase==EPhase::Finished)
	{
		if (Stage==319 && Completed<2)
		{
			if (Since>1.2) { Choose(TEXT("Rock, paper, scissors")); }
			return;
		}
		if (Since>4.25) { Finished=true; }
	}
	else { Reason=TEXT("unexpected end of match"); }
}
