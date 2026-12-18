#include "SpacePadTake.h"

#include "Components/SkeletalMeshComponent.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceOptions.h"
#include "SpaceSite.h"
#include "SpaceTalkRows.h"
#include "UnrealClient.h"

bool FSpacePadTake::Begin(int32 Id, ASpaceSite& Site, ASpaceCharacter& Walker, FVector& Stand, FVector& Facing)
{
	*this = {};
	Stage = Id;
	double Best = 1.e8;
	for (AActor* Actor : Site.Folk())
	{
		auto* Local = Cast<ASpaceNpc>(Actor);
		if (!Local || !Local->CanConverse() || Local->Person() < 0 || Local->IsFighter() || Local->IsStreetcarDriver() ||
			Local->Leading() || Local->OnDayTrip()) { continue; }
		if (Id == 323 && Local->Trade() != TEXT("dock_master")) { continue; }
		if (Id == 322 && (Local->IsArrivedAtSmartSlot() || !Local->GetActiveHeldPropId().IsNone())) { continue; }
		const double Cost = (Id == 322 && Local->Trade() != TEXT("farmer") ? 500. : 0.) +
			(Local->IsCalmAndStationary() ? 0. : 190.) + Local->SpeakerSeed()%29u;
		FVector Point;
		if (Cost >= Best || !Local->FindTalkApproach(&Walker,Point)) { continue; }
		Best = Cost;
		Resident = Local;
		Stand = Point;
		Facing = (Local->FloorPoint()-Point).GetSafeNormal();
	}
	if (auto* Person = Resident.Get()) { Person->ReadyForCloseup(true); return true; }
	return false;
}

void FSpacePadTake::Step(ASpaceGameMode& Game, ASpaceCharacter& Walker, double Dt, const FString& Folder)
{
	Walker.Script = ASpaceCharacter::FCommands();
	if (Done()) { return; }
	auto* Person = Resident.Get();
	auto& Menu = Game.Menu();
	if (!Person) { Reason = TEXT("speaker gone"); return; }
	const auto& Page = Menu.Page();
	const auto& Settings = FSpaceOptions::Get();
	const FVector Up = Walker.GetActorUpVector();
	if (Visit == EVisit::Approach && Since == 0.) { Start = Walker.GetActorLocation(); }
	Travel = FMath::Max(Travel,FVector::VectorPlaneProject(Walker.GetActorLocation()-Start,Up).Size());
	Since += Dt;
	NextPress -= Dt;
	SpacePad::FInput Keys;
	const auto Go = [&](EVisit Next)
	{
		Visit = Next;
		Since = 0.;
		NextPress = .12;
	};
	const auto Capture = [&](const TCHAR* Suffix)
	{
		if (FScreenshotRequest::IsScreenshotRequested()) { return false; }
		FScreenshotRequest::RequestScreenshot(Folder / FString::Printf(TEXT("pad_%d_%s.png"),Stage,Suffix),true,false);
		return true;
	};
	// Read labels to locate the destination but only the ordinary selector
	// can move the cursor or commit a row.
	const auto Choose = [&](int32 Goal, EVisit Next)
	{
		if (NextPress > 0.) { return; }
		if (!Page.Rows.IsValidIndex(Goal) || !Page.Rows[Goal].Act) { Reason = TEXT("choice missing"); return; }
		if (Menu.Cursor() == Goal)
		{
			Keys.South = true;
			Go(Next);
			return;
		}
		if (++Steps > 40) { Reason = TEXT("cursor stuck"); return; }
		const bool Down = Goal > Menu.Cursor();
		if (Stage == 322) { Keys.Down = Down; Keys.Up = !Down; }
		else { Keys.Walk.Y = Down ? -.8 : .8; }
		NextPress = .16;
	};
	const auto* Body = Person->BodyMesh();
	const auto* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const bool bRaised = Pose && Pose->Bridge.SpeechCue.bHandsFree &&
		Pose->UpperBodySample.bSpeakingGesture && Pose->UpperBodySample.Weight > .62f;
	switch (Visit)
	{
	case EVisit::Approach:
	case EVisit::Again:
		if (Menu.IsOpen())
		{
			if (!Person->InDialogue() || Page.SpokenLine.IsEmpty() || !Menu.UsingPad() || Menu.Exchanges() != 1)
			{
				Reason = TEXT("wrong conversation");
				return;
			}
			if (Visit == EVisit::Again) { Go(EVisit::Welcome); }
			else { Greeting = Page.SpokenLine; Go(EVisit::Greet); }
		}
		else
		{
			const FVector Front = FVector::VectorPlaneProject(Walker.LookDirection(),Up).GetSafeNormal();
			const FVector Ray = (Person->TalkPoint()-Walker.InteractionHeadCm()).GetSafeNormal();
			const double Yaw = FMath::Atan2(Ray.Dot(Up.Cross(Front)),Ray.Dot(Front));
			const double Pitch = FMath::Asin(FMath::Clamp(Ray.Dot(Up),-1.,1.)) - Walker.LookPitchRad();
			Keys.Look = {FMath::Clamp(4.*Yaw,-.85,.85),FMath::Clamp(4.*Settings.Pitch(Pitch),-.85,.85)};
			if (Visit == EVisit::Approach && Since > .11 && Since < .33 && Travel < 14.)
			{
				Keys.Walk.Y = FVector::Distance(Start,Person->GetActorLocation()) > 141. ? .43 : -.43;
			}
			if (Since > .70 && NextPress <= 0. && Person->HasVisibleAppearance() && Walker.IsFocusingOn(Person))
			{
				Keys.South = true;
				NextPress = .43;
			}
			if (Since > 4.) { Reason = TEXT("could not greet"); }
		}
		break;
	case EVisit::Greet:
		if (Stage == 323 && Since > .67 && !bCaptured) { bCaptured = Capture(TEXT("clerk")); }
		if (Since < 1.1) { break; }
		if (Stage == 323)
		{
			// A service can be the first row. Step off it and return so
			// that even a short page exercises analog list movement.
			if (!Steps)
			{
				Keys.Walk.Y = -.8;
				++Steps;
				NextPress = .24;
				break;
			}
			Choose(Page.Rows.IndexOfByPredicate([](const auto& R) { return R.Right == TEXT("PORT"); }),EVisit::Service);
		}
		else
		{
			Choose(Page.Rows.IndexOfByPredicate([](const auto& R) { return R.Left == TEXT("What keeps you here?"); }),EVisit::Accent);
		}
		break;
	case EVisit::Accent:
		if (bRaised && Since > .29 && Pose->Bridge.ReplyTime > .25f && Page.Replay)
		{
			Story = Page.SpokenLine;
			Exchanges = Menu.Exchanges();
			PriorVoice = Pose->Bridge.ReplyTime;
			Keys.West = true;
			Go(EVisit::Replay);
		}
		else if (Since > 3.) { Reason = TEXT("missing voiced gesture"); }
		break;
	case EVisit::Replay:
		if (!Pose || Story == Greeting || Page.SpokenLine != Story || Exchanges != 2 || Menu.Exchanges() != Exchanges)
		{
			Reason = TEXT("replay changed the story");
			break;
		}
		bReplayed |= Person->HasTimedVoice() && Pose->Bridge.bIsSpeaking && Pose->Bridge.ReplyTime < PriorVoice-.13;
		if (Since > .54 && bRaised && Pose->UpperBodySample.Weight > .76f && !bCaptured) { bCaptured = Capture(TEXT("replay")); }
		if (Since > 1.48) { Choose(0,EVisit::Follow); }
		break;
	case EVisit::Follow:
		if (Since < 1.15) { break; }
		FollowUp = Page.SpokenLine;
		if (Menu.Exchanges() != 3 || FollowUp == Story) { Reason = TEXT("missing follow-up"); break; }
		Keys.North = true;
		Go(EVisit::Read);
		break;
	case EVisit::Read:
		if (!Menu.Reading() || Menu.ReadingLine() != Story) { Reason = TEXT("history opened at wrong line"); break; }
		if (Since > .52) { Capture(TEXT("history")); Keys.LB = true; Go(EVisit::Older); }
		break;
	case EVisit::Older:
		if (Menu.ReadingLine() != Greeting) { Reason = TEXT("earlier line missing"); break; }
		if (Since > .56) { Keys.RB = true; Go(EVisit::Newer); }
		break;
	case EVisit::Newer:
		if (Menu.ReadingLine() != Story) { Reason = TEXT("later line missing"); break; }
		if (Since > .41) { Keys.East = true; Go(EVisit::Return); }
		break;
	case EVisit::Return:
		if (Menu.Reading() || Menu.Exchanges()!=3 || Page.SpokenLine != FollowUp) { Reason = TEXT("history changed the reply"); break; }
		bRead = true;
		if (Since > .41) { Go(EVisit::Goodbye); }
		break;
	case EVisit::Goodbye:
		Choose(Page.Rows.IndexOfByPredicate([](const auto& R) { return R.Left == SpaceTalkRows::Leave; }),EVisit::Release);
		// Continue to hold both sticks across the frame where A closes the conversation.
		if (Keys.South) { Keys.Look.X = .85; Keys.Walk.Y = .92; }
		break;
	case EVisit::Release:
		if (Menu.IsOpen()) { Reason = TEXT("same press opened a second menu"); break; }
		if (Since < .36) { Keys.Look.X = .85; Keys.Walk.Y = .92; }
		if (Since > .56) { bLeft = true; Go(EVisit::Again); }
		break;
	case EVisit::Welcome:
		if (Since > .87 && Person->InDialogue() && Menu.UsingPad()) { Go(EVisit::Complete); }
		break;
	case EVisit::Service:
		if (Page.Tabs.Num() < 4 || Page.Tab != 1 || Menu.Reading() || Menu.Exchanges() != 0)
		{
			Reason = TEXT("job board not reached");
			break;
		}
		if (Since > .94) { Keys.LB = true; Go(EVisit::Market); }
		break;
	case EVisit::Market:
		if (Page.Tab != 0 || Page.Tabs.Num() < 4) { Reason = TEXT("wrong market tab"); break; }
		if (Since > .88) { Capture(TEXT("market")); Keys.RB = true; Go(EVisit::Jobs); }
		break;
	case EVisit::Jobs:
		if (Since > .89)
		{
			bTabs = Menu.IsOpen() && Menu.UsingPad() && Page.Tab == 1 && Page.Tabs.Num() >= 4;
			Go(EVisit::Complete);
		}
		break;
	case EVisit::Complete: break;
	}

	const auto& Input = Menu.ReadPad(Keys,Dt);
	Input.ApplyTo(Walker.Script.GetValue(),Dt,Settings.LookSpeed,Settings.bInvertLook);
	bMoved |= Input.Walk.Size2() > 0.;
	if (Input.Menu) { Menu.ApplyPad(Input.Action); }
	if (Visit == EVisit::Release && (Walker.Script->bUse || Walker.Script->Forward != 0. || Walker.Script->YawRad != 0.))
	{
		Reason = TEXT("input leaked through closing menu");
	}
}

bool FSpacePadTake::Done() const
{
	return Visit == EVisit::Complete || !Reason.IsEmpty();
}

bool FSpacePadTake::Report(FString& Note) const
{
	const auto* Person = Resident.Get();
	const bool Pass = Person && Visit == EVisit::Complete && Reason.IsEmpty() && bMoved && Travel > 1. &&
		(Stage == 322 ? bReplayed && bRead && bLeft : bTabs);
	Note = FString::Printf(TEXT("controller=%d %s step=%d walk=%.2fcm moves=%d replay=%d cut=%.2fs history=%d left=%d tabs=%d %s"),
		Pass, Person ? *Person->Name() : TEXT("none"), int32(Visit),Travel,Steps,bReplayed,PriorVoice,bRead,bLeft,bTabs,*Reason);
	return Pass;
}
