#include "SpaceWalkTake.h"
#include "SpaceGameMode.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"
#include "SpaceWalkPhrases.h"
#include "SpaceCallPhrases.h"
#include "Components/CapsuleComponent.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

bool FSpaceWalkTake::Begin(ASpaceGameMode& Realm, ASpaceSite& Site, FVector& At, FVector& Forward, const bool bMakeCall)
{
	*this = {};
	bCall = bMakeCall;
	double Best = 1.e9;
	const auto Up = Site.GetActorUpVector();
	for (AActor* Actor : Site.Folk())
	{
		auto* Local = Cast<ASpaceNpc>(Actor);
		if (!Local || !Local->CanConverse() || Local->Person() < 0 || Local->IsSeated()) { continue; }
		if (bCall)
		{
			const auto* Who = Realm.Politics().Person(Local->Person());
			if (!Who || Who->Spot < 0 || Who->CallDay >= 0 || Realm.Politics().AttitudeTier(*Who) < ESpaceStanding::Neutral) { continue; }
		}
		for (const TCHAR* Trade : {TEXT("trader"), TEXT("bartender"), TEXT("dock_master"), TEXT("mechanic")})
		{
			auto* Other = Realm.FindContact(Local, Trade);
			if (!Local->CanShowWay(Other)) { continue; }
			const FVector Gap = Other->FloorPoint() - Local->FloorPoint();
			if (Gap.Size() < 1150. || Gap.Size() > 4100.) { continue; }
			const double Cost = FMath::Abs(Gap.Size()-1660.) + 6.*FMath::Abs(Gap.Dot(Up))
				+ (Local->IsCalmAndStationary() ? 0. : 560.);
			FVector Stand;
			if (Cost < Best && Local->FindTalkApproach(Realm.PlayerCharacter(), Stand))
			{
				Best = Cost;
				At = Stand;
				Forward = (Local->FloorPoint() - Stand).GetSafeNormal();
				Guide = Local;
				Contact = Other;
			}
		}
	}
	if (!Guide.IsValid()) { return false; }
	Realm.LocalGuide = Guide;
	Realm.GuideSeconds = 16.;
	UE_LOG(LogTemp, Display, TEXT("[introduction] guide=%s (%s) contact=%s (%s) gap=%.2fm"),
		*Guide->Name(), *Guide->Trade(), *Contact->Name(), *Contact->Trade(),
		FVector::Dist(Guide->FloorPoint(),Contact->FloorPoint())*.01);
	return true;
}

void FSpaceWalkTake::Visit(ASpaceGameMode& Realm, ASpaceCharacter& Guest, const FString& Folder, const int32 Id, const double Dt)
{
	ASpaceCharacter::FCommands Cmd;
	Guest.Script = Cmd;
	if (Done()) { return; }
	static const bool bListen = FParse::Param(FCommandLine::Get(),TEXT("ListenThrough"));
	auto* Local = Guide.Get();
	auto* Other = Contact.Get();
	if (!Local || !Other || !Local->CanConverse() || !Other->CanConverse()) { Error = TEXT("missing resident"); return; }
	const auto Up = Guest.GetActorUpVector();
	const auto Feet = Guest.GetActorLocation() - Up*Guest.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const auto Where = Local->FloorPoint();
	const auto Eye = Guest.InteractionHeadCm();
	const auto Forward = FVector::VectorPlaneProject(Guest.LookDirection(), Up).GetSafeNormal();
	auto& Menu = Realm.Menu();
	Time += Dt;
	if (Step >= EStep::Wait)
	{
		const double Travel = FVector::Dist(Where, Prior);
		MaxStep = FMath::Max(MaxStep, Travel);
		if (Step < EStep::Book) { RoundTrip += Travel; }
		else if (Step >= EStep::Await) { VisitTravel += Travel; }
		Prior = Where;
		const double PlayerMove = FVector::Dist(LastPlayer, Feet);
		PlayerStep = FMath::Max(PlayerStep, PlayerMove);
		PlayerTravel += PlayerMove;
		LastPlayer = Feet;
		if (Local->Leading() && !Local->InDialogue())
		{
			PeakJaw = FMath::Max(PeakJaw, double(Local->SpeechShape().X));
			bVoice |= Local->HasTimedVoice() && Local->SpeechShape().X > .08f;
		}
		if (Local->Introducing() == Other) { bHere = true; }
		if (!Local->Leading() && !bHere) { Error = TEXT("guide left before introduction"); return; }
	}
	if (Step == EStep::Ask || Step == EStep::Choose || Step == EStep::Invite || Step == EStep::Listen)
	{
		if (!Menu.IsOpen())
		{
			if (Time > 1.25) { Error = TEXT("no prompt"); }
			return;
		}
		// Record the normal UI path without clicking through the end
		// of a line. Leave quick menu and interruption tests unchanged.
		if (Step == EStep::Listen && !Realm.Dialogue.Greeting.IsEmpty())
		{
			if (Time > 15.) { Error = TEXT("guide never yielded the floor"); }
			return;
		}
		if (bListen && Step == EStep::Listen && !bFirstMeeting && Time>.62 && !FScreenshotRequest::IsScreenshotRequested())
		{
			FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,FString::Printf(TEXT("introduced_%d.png"),Id)),true,false);
			bFirstMeeting = true;
		}
		if (bListen && Time < 15. && (Step == EStep::Listen ? Other : Local)->FinishingReply(.27f)) { return; }
		if (bLastExchange)
		{
			Menu.Close();
			Step = EStep::Return;
			Time = 0.;
			return;
		}
		if (Time < .74) { return; }
		Time = 0.;
		if (Step == EStep::Ask && Menu.Find(TEXT("Can you point me")))
		{
			Menu.Pick();
			Step = EStep::Choose;
		}
		else if (Step == EStep::Choose && Menu.Find(Other->Job()))
		{
			Menu.Pick();
			Step = EStep::Invite;
		}
		else if (Step == EStep::Invite && Realm.LocalGuide.Get() == Other && Menu.Find(TEXT("Would you walk")))
		{
			if (bCall && !bExchanged)
			{
				if (!Menu.Find(TEXT("Could we exchange"))) { Error = TEXT("no direct line offered"); return; }
				Menu.Pick();
				const auto* Who = Realm.Politics().Person(Local->Person());
				bExchanged = Who && Who->CallDay == Realm.Books().Day() && Who->CallSeed == Local->SpeakerSeed()
					&& Who->bCallUpper == Local->UpperVoice() && !Menu.Find(TEXT("Could we exchange"));
				if (!bExchanged) { Error = TEXT("could not store guide"); }
				else if (!FScreenshotRequest::IsScreenshotRequested())
				{
					FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("contact_exchange.png")), true, false);
				}
				return;
			}
			Menu.Pick();
			if (Menu.IsOpen() || Realm.WalkingGuide.Get() != Local) { Error = TEXT("no route to destination"); return; }
			Prior = Start = Where;
			LastPlayer = Feet;
			Step = EStep::Wait;
		}
		else if (Step == EStep::Listen && Other->InDialogue())
		{
			bWelcomed = Menu.Page().SpokenLine == SpaceWalk::Welcome;
			if (bCall && Menu.Find(TEXT("Could we exchange")))
			{
				Menu.Pick();
				// Round-trip through the regular save format without writing
				// a player slot. Live person IDs can change on reload.
				auto Clone = MakeUnique<FSpaceFactions>();
				Clone->Load(Realm.Politics().Save());
				int32 Found = 0;
				for (const auto* Met : {Local,Other})
				{
					const auto* Before = Realm.Politics().Person(Met->Person());
					if (!Before || Before->CallDay < 0) { continue; }
					for (const auto& After : Clone->People())
					{
						if (Before->Spot == After.Spot && Before->Place == After.Place && Before->Name == After.Name &&
							After.CallDay == Before->CallDay && After.CallSeed == Met->SpeakerSeed() &&
							After.bCallUpper == Met->UpperVoice() && After.CallWork == Met->Job() &&
							After.CallPort == Before->CallPort && !After.CallPort.IsEmpty()) { ++Found; break; }
					}
				}
				bRemembered = Found == 2;
			}
			if (bCall && !bRemembered) { Error = TEXT("missing address on reload"); }
			if (bListen && bCall) { bLastExchange=true; return; }
			Menu.Close();
			Step = EStep::Return;
		}
		else { Error = TEXT("expected choice missing"); }
		return;
	}
	if (Step == EStep::Return)
	{
		EndGap = FVector::Dist(Start, Where);
		if (!Local->OnNeighbourWalk())
		{
			if (!bCall) { Step = EStep::Home; return; }
			Realm.OpenLedger();
			if (!Menu.Tab(TEXT("Contacts")) || !Menu.Find(Local->Name()))
			{
				Error = TEXT("missing guide in books"); return;
			}
			Step = EStep::Book;
			Time = 0.;
			return;
		}
	}
	if (Step >= EStep::Book && Step <= EStep::Request)
	{
		if (!Menu.IsOpen()) { Error = TEXT("books closed unexpectedly"); return; }
		if (bListen && Time < 15. && Realm.ListeningToCall(.24)) { return; }
		if (Time < (Step == EStep::Check ? 1.87 : 1.05)) { return; }
		Time = 0.;
		auto Photo = [&Folder](const TCHAR* File)
		{
			if (!FScreenshotRequest::IsScreenshotRequested()) { FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,File),true,false); }
		};
		if (Step == EStep::Book)
		{
			Photo(TEXT("contact_book.png"));
			Step = EStep::Connect;
		}
		else if (Step == EStep::Connect)
		{
			if (!bPickedUp)
			{
				Menu.Pick();
				bAnswered = Menu.Page().CallRecipient == Local->Person();
				bSignal = Realm.ReceivingLine();
				bPickedUp = true;
				if (bListen && bAnswered) { return; }
			}
			if (!bAnswered || !Menu.Find(TEXT("How's your day"))) { Error = TEXT("no answer"); return; }
			Menu.Pick();
			bSignal &= Realm.ReceivingLine();
			Step = EStep::Check;
		}
		else if (Step == EStep::Check)
		{
			Photo(TEXT("contact_receiver.png"));
			if (!Menu.Find(TEXT("Where can I"))) { Error = TEXT("cannot ask for address"); return; }
			Step = EStep::Find;
		}
		else if (Step == EStep::Find)
		{
			Menu.Pick();
			bRoute = Realm.LocalGuide.Get() == Local && Realm.GuideSeconds > 170.;
			if (!Menu.Find(TEXT("Can you come"))) { Error = TEXT("no invitation"); return; }
			Step = EStep::Request;
		}
		else
		{
			Menu.Pick();
			if (!Local->ComingOver()) { Error = TEXT("could not arrange visit"); return; }
			Step = EStep::Await;
		}
		return;
	}
	if (Step == EStep::Await)
	{
		if (Menu.IsOpen())
		{
			if (Time < 1.24 || (bListen && Time < 15. && Realm.ListeningToCall(.24))) { return; }
			if (!FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("contact_meeting.png")),true,false);
			}
			Menu.Back();
			Menu.Close();
			return;
		}
		if (!Local->ComingOver() || Time > 55.) { Error = TEXT("visitor missing"); return; }
		if (Local->WaitingForVisitor())
		{
			VisitGap = FVector::Dist(Feet,Where);
			bArrived = VisitGap < 234. && Local->ClearToSpeak(Guest,Eye);
			Step = EStep::ComeIn;
			Time = 0.;
		}
	}
	if (Step == EStep::Reunion)
	{
		if (Time < 1.37) { return; }
		bGreeted = Menu.IsOpen() && Local->InDialogue() && !Local->Leading() &&
			Menu.Page().SpokenLine == SpaceCalls::Arrived[Local->SpeakerSeed()%2u] && !Realm.PersonalCall;
		if (!FScreenshotRequest::IsScreenshotRequested())
		{
			FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("contact_reunion.png")),true,false);
		}
		Step = EStep::Farewell;
		Time = 0.;
		return;
	}
	if (Step == EStep::Farewell)
	{
		if (Time < .64 || (bListen && Time < 15. && Local->FinishingReply(.27f))) { return; }
		if (Menu.IsOpen()) { Menu.Close(); }
		if (!Local->OnNeighbourWalk())
		{
			EndGap = FMath::Max(EndGap,FVector::Dist(Where,Start));
			Step = EStep::Home;
			return;
		}
	}
	if (Local->WaitingForVisitor() && Step == EStep::Wait)
	{
		Wait += Dt;
		if (Wait < .35) { Stop = Where; }
		else
		{
			Drift = FMath::Max(Drift, FVector::Dist(Where, Stop));
			const FVector ToGuest = FVector::VectorPlaneProject(Feet-Where, Up).GetSafeNormal();
			Turn = FMath::Max(Turn, Local->GetActorForwardVector().Dot(ToGuest));
		}
		if (Wait > 1.85 && !bSaved && !FScreenshotRequest::IsScreenshotRequested())
		{
			FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder, FString::Printf(TEXT("waiting_for_you_%d.png"), Id)), true, false);
			bSaved = true;
		}
		if (Wait > 2.3) { Step = EStep::Follow; Time = 0.; }
	}
	if (Step == EStep::Wait && Time > 14.) { Error = TEXT("guide never waited"); return; }
	if (Step == EStep::Follow && !Local->WaitingForVisitor())
	{
		bResumed |= FVector::Dist(Where,Stop) > 155.;
		if (bHere && Realm.JustIntroduced.Get() == Other) { Step = EStep::Hello; Time = 0.; }
	}
	const bool bTalk = Step == EStep::Meet || Step == EStep::Hello || Step == EStep::ComeIn;
	auto* Aim = Step == EStep::Hello ? Other : Local;
	const auto Face = Aim->TalkPoint() - Eye;
	const double Range = Face.Size();
	FVector Ray = Face;
	const bool bClear = Aim->ClearToSpeak(Guest, Eye);
	if (!bClear && Step != EStep::Wait && Step != EStep::Return && !Realm.GuidePath.Steps.IsEmpty())
	{
		Ray = Realm.GuidePath.Steps[0] - Feet;
	}
	const double Yaw = FMath::Atan2(Ray.Dot(Up.Cross(Forward)), Ray.Dot(Forward));
	const double Pitch = FMath::Asin(FMath::Clamp(Face.GetSafeNormal().Dot(Up),-1.,1.)) - (bTalk ? 0. : .055);
	Cmd.YawRad = FMath::Clamp(Yaw, -3.6*Dt, 3.6*Dt);
	Cmd.PitchRad = FMath::Clamp(Pitch-Guest.LookPitchRad(), -1.9*Dt, 1.9*Dt);
	if (bTalk && Time > .63 && Range < 242. && Guest.IsFocusingOn(Aim) && FMath::Abs(Yaw) < .09
		&& Aim->HasAppearance() && !Aim->HasDistantBody())
	{
		Cmd.bUse = true;
		Step = Step == EStep::Meet ? EStep::Ask : Step == EStep::ComeIn ? EStep::Reunion : EStep::Listen;
		Time = 0.;
	}
	else if ((bTalk || Step == EStep::Follow) && (!bClear || Range > (bTalk ? 172. : 208.))
		&& FMath::Abs(Yaw) < .53)
	{
		Cmd.bWalk = Range < 430.;
		Cmd.Forward = Range < 285. && !bTalk ? .72 : 1.;
	}
	if (bTalk && Time > 12.) { Error = FString::Printf(TEXT("out of reach %.1fcm visible=%d"), Range, bClear); }
	Guest.Script = Cmd;
}

bool FSpaceWalkTake::Report(FString& Note) const
{
	Note = FString::Printf(TEXT("phase=%d wait=%.2fs drift=%.1fcm turn=%.2f resumed=%d jaw=%.2f voice=%d arrived=%d greeted=%d round=%.1fm max=%.1fcm home=%.1fcm guest=%.1fm step=%.1fcm %s"),
		int32(Step), Wait, Drift, Turn, bResumed, PeakJaw, bVoice, bHere, bWelcomed, RoundTrip*.01, MaxStep, EndGap, PlayerTravel*.01, PlayerStep, *Error);
	if (bCall)
	{
		Note += FString::Printf(TEXT(" contacts=%d saved=%d answered=%d signal=%d directions=%d met=%d gap=%.1fcm visit=%.1fm hello=%d"),
			bExchanged,bRemembered,bAnswered,bSignal,bRoute,bArrived,VisitGap,VisitTravel*.01,bGreeted);
		if (!bExchanged || !bRemembered || !bAnswered || !bRoute || !bArrived || !bGreeted || VisitTravel < 1100.) { return false; }
	}
	return Step == EStep::Home && Error.IsEmpty() && Wait > 2. && Drift < 18. && Turn > .69 && bResumed &&
		PeakJaw > .12 && bHere && bWelcomed && RoundTrip > 1000. && MaxStep < 65. && EndGap < 65. &&
		PlayerTravel > 470. && PlayerStep < 155.;
}
