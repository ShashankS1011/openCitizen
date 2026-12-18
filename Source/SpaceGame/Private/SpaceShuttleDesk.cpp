#include "SpaceShuttle.h"

#include "Engine/World.h"
#include "Dom/JsonObject.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceShuttleSpeech.h"
#include "SpaceShuttleStorage.h"
#include "SpaceSite.h"

namespace StarlingLetter
{
	using namespace SpaceShuttleSpeech;
	using Starling::EAction;

	static const TCHAR* Choice(EAction Action)
	{
		switch (Action)
		{
		case EAction::Accept: return TEXT("I can carry the first flight cover.");
		case EAction::Deliver: return TEXT("Here's the envelope from your cousin.");
		case EAction::Present: return TEXT("Both marks. Ready for the frame?");
		case EAction::Completed: return TEXT("Could I take another cover?");
		default: return TEXT("Where do I take this envelope?");
		}
	}

	static const TCHAR* Answer(EAction Action,int32 Port,const Starling::Cover& Mail)
	{
		switch (Action)
		{
		case EAction::Accept: return Port ? AcceptBelow : AcceptAbove;
		case EAction::Deliver: return Port ? HandBelow : HandAbove;
		case EAction::Present: return Port ? BackBelow : BackAbove;
		case EAction::Completed: return Already;
		default: return Mail.Destination()==1 ? TakeDown : TakeUp;
		}
	}

	static const TCHAR* Mark(EAction Action)
	{
		switch (Action)
		{
		case EAction::Accept: return TEXT("AIR MAIL");
		case EAction::Deliver: return TEXT("POSTMARK");
		case EAction::Present: return TEXT("FRAME");
		default: return TEXT("COVER");
		}
	}

	static bool Writes(EAction Action)
	{
		return Action==EAction::Accept || Action==EAction::Deliver || Action==EAction::Present;
	}

	static const TCHAR* PortName(int32 Port) { return Port ? TEXT("Meridian") : TEXT("Highport"); }
}

int32 FSpaceShuttle::Desk(const ASpaceNpc& Speaker,bool bPrinter) const
{
	if (!InService() || Speaker.IsAway() || Speaker.IsOutOfIt()
		|| Speaker.Trade()!=(bPrinter ? TEXT("merchant") : TEXT("trader"))) { return INDEX_NONE; }
	const FVector Post=Speaker.WorkPost();
	if (FVector::DistSquared(Post,Speaker.FloorPoint())>FMath::Square(110.)) { return INDEX_NONE; }
	for (int I=0; I<2; ++I)
	{
		if (Speaker.BelongsTo()!=Ports[I].Site.Get()) { continue; }
		const FVector Desired=bPrinter ? FVector(-1287.7,529.8,0.) : FVector(552.6,1043.2,0.);
		if (FVector::DistSquared(Post,Room(I).TransformPositionNoScale(Desired))<FMath::Square(66.)) { return I; }
	}
	return INDEX_NONE;
}

FString FSpaceShuttle::Greeting(const ASpaceNpc& Speaker) const
{
	using namespace SpaceShuttleSpeech;
	if (Desk(Speaker,true)!=INDEX_NONE) { return Watch; }
	const int32 Port=Desk(Speaker,false);
	if (Port==INDEX_NONE) { return FString(); }
	switch (Mail.At(Port))
	{
	case Starling::EAction::Deliver: return Port ? CameDown : CameUp;
	case Starling::EAction::Present: return Home;
	case Starling::EAction::Completed: return Reunion;
	default: return Port ? Below : Above;
	}
}

void FSpaceShuttle::Receipt(ASpaceGameMode& Realm,int32 Port)
{
	SetStamps();
	FString Message=TEXT("Your first flight cover is on the wall at both ports.");
	if (!Mail.Done())
	{
		Message=FString::Printf(TEXT("%s postmark   /   Fly to %s and visit the counter."),
			Port ? TEXT("Red") : TEXT("Blue"),StarlingLetter::PortName(Mail.Destination()));
	}
	Realm.Announce(Message);
	if (const auto* Visitor=Realm.Walker.Get())
	{
		SpaceMechAudio::PlayOneShot(Realm.GetWorld(),ESpaceMechSound::ElevatorLatch,
			Visitor->InteractionHeadCm()+Visitor->InteractionAim()*123.,.216f,1.47f);
	}
}

void FSpaceShuttle::Options(ASpaceGameMode& Realm,FSpaceMenuPage& Page,ASpaceNpc& Speaker)
{
	using namespace StarlingLetter;
	using namespace SpaceShuttleSpeech;

	const int32 Shop=Desk(Speaker,true);
	auto Ask=[&](const TCHAR* Question,const TCHAR* Label,const TCHAR* Response)
	{
		Page.Add(Question,FString(),Label).Act=[&Realm,Response]() { Realm.Respond(Response,true,true); };
	};
	if (Shop!=INDEX_NONE)
	{
		Ask(Shop ? TEXT("You make the paper here?") : TEXT("How does the press work?"),
			Shop ? TEXT("PAPER") : TEXT("PRESS"),Shop ? Papers : Cylinder);
		Ask(TEXT("What's a first flight cover?"),TEXT("AIR MAIL"),First);
		return;
	}
	const int32 Port=Desk(Speaker,false);
	if (Port==INDEX_NONE) { return; }
	const auto Action=Mail.At(Port);
	const auto Revision=Mail.Revision;
	Page.Add(Choice(Action),FString(),Mark(Action)).Act=[this,&Realm,Port,Action,Revision]()
	{
		const auto* Local=Realm.Dialogue.Speaker.Get();
		const auto* By=Realm.Walker.Get();
		if (!Local || !By || By->IsDown() || By->IsHidden() || !Local->CanConverse() || Desk(*Local,false)!=Port
			|| FVector::DistSquared(By->GetActorLocation(),Local->GetActorLocation())>FMath::Square(362.)
			|| Revision!=Mail.Revision || Action!=Mail.At(Port))
		{
			Realm.Respond(Hold);
			return;
		}
		if (Writes(Action))
		{
			if (!Mail.Exchange(Port,Action,Revision)) { Realm.Respond(Hold); return; }
			Receipt(Realm,Port);
		}
		Realm.Respond(Answer(Action,Port,Mail),true,true);
	};
	Ask(TEXT("What's the fare? What about my ship?"),TEXT("PASSAGE"),Passage);
	Ask(Port ? TEXT("How do I get into town?") : TEXT("Where's the train?"),
		Port ? TEXT("PIER") : TEXT("TRAIN"),Port ? Pier : Gallery);
	Ask(TEXT("What's a first flight cover?"),TEXT("PRINT"),First);
}

void FSpaceShuttle::Leaflet(ASpaceGameMode& Realm,FSpaceMenuPage& Page,int32 Port,bool bCover)
{
	using namespace StarlingLetter;
	const auto* Site=Ports[Port].Site.Get();
	const auto* Walker=Realm.Walker.Get();
	if (!InService() || !Walker || !Site || Site->IsHidden()) { return; }
	ASpaceNpc* Agent=nullptr;
	for (AActor* Actor : Site->Folk())
	{
		auto* Local=Cast<ASpaceNpc>(Actor);
		if (IsValid(Local) && IsClerk(*Local,Port) && Local->CanConverse()) { Agent=Local; break; }
	}
	Page.Title=TEXT("STARLING POST");
	Page.Subtitle=bCover ? TEXT("POSTAL ARCHIVE     /     ISSUE 01") : TEXT("SKYLARK     /     MAIL & PASSENGERS");
	Page.Status=TEXT("DAILY    /    NO FARE");
	Page.Glyph=TEXT("ship");

	const FString Other=PortName(1-Port);
	const FString Flight=FString::Printf(TEXT("To %s"),*Other);
	auto Route=[&]()
	{
		auto& Row=Page.Add(Flight,TEXT("DIRECT"),TEXT("90 s"));
		Row.Detail.Kind=TEXT("OBSERVATION     /     SEAT 01");
		Row.Detail.Title=Port ? TEXT("Highport   /   Rim Transfer") : TEXT("Meridian   /   Capital Quay");
		Row.Detail.Body=TEXT("Walk through the gate under the clock. Take the red seat at the front of the Skylark. Look out through the nose. Boarding begins as you sit down.");
		Row.Detail.Stat(TEXT("Post office"),Port ? TEXT("Lantern Room") : TEXT("Rim Transfer"));
		Row.Detail.Stat(TEXT("Return"),TEXT("No ticket needed"));
		auto& VesselRow=Page.Add(TEXT("Returning to your ship"));
		ShipTicket(Realm,VesselRow.Detail,Port);
	};
	if (!bCover) { Route(); }

	const auto Action=Mail.At(Port);
	const auto Revision=Mail.Revision;
	auto& Case=Page.Add(TEXT("First flight cover"),FString(),FString::Printf(TEXT("%d / 2"),Stamps(Port)));
	Case.Detail.Kind=TEXT("ISSUE 01     /     BLUE AND VERMILION");
	Case.Detail.Title=Mail.Done() ? TEXT("A place on the wall") : TEXT("Two halves of a drawing");
	if (Mail.Done())
	{
		Case.Detail.Body=TEXT("The red tower fits inside the blue ring. In the window of the tower, somebody has drawn a little mail boat. Below it is a pencil note. For our first passenger.");
	}
	else if (Mail.Pending())
	{
		Case.Detail.Body=Mail.Brought && Mail.Destination()==Port
			? TEXT("The flight is entered in the log. Take the cover to the postal counter here.")
			: FString::Printf(TEXT("Take the Skylark to %s. The clerk there will recognise this envelope."),PortName(Mail.Destination()));
	}
	else
	{
		Case.Detail.Body=TEXT("One cousin prints the stamps in orbit. The other makes the paper by the bay. They need someone to carry the very first envelope there and back on the Skylark.");
	}
	if (Agent) { Case.Detail.Stat(TEXT("Counter"),Agent->Name()); }
	if (bCover && Writes(Action) && (!Agent || bNoCrew))
	{
		// An unattended desk still allows players to stamp and frame the
		// cover. This never gates the independently usable passenger cabin.
		Page.Add(Choice(Action),FString(),TEXT("SELF SERVICE")).Act=[this,&Realm,Port,Revision,Action]()
		{
			const auto* Visitor=Realm.Walker.Get();
			const FVector CasePoint=Room(Port).TransformPositionNoScale(FVector(-362.2,779.,148.8));
			if (Visitor && !Visitor->IsDown() && !Visitor->IsHidden() && Near(*Visitor,15.)==Port
				&& FVector::DistSquared(CasePoint,Visitor->InteractionHeadCm())<=FMath::Square(240.)
				&& Mail.Exchange(Port,Action,Revision))
			{
				Receipt(Realm,Port);
			}
		};
	}
	if (bCover) { Route(); }
}

void FSpaceShuttle::Save(const ASpaceGameMode& Realm,const TSharedRef<FJsonObject>& Root)
{
	const int32 Code=Realm.StarlingPost() ? Realm.StarlingPost()->Mail.Code() : Realm.KeptPostmarks;
	Starling::Storage::Write(Root,Code);
}

void FSpaceShuttle::Load(ASpaceGameMode& Realm,const TSharedPtr<FJsonObject>& Root)
{
	Realm.KeptPostmarks=Starling::Storage::Read(Root);
	if (auto* Line=Realm.StarlingPost())
	{
		Line->Mail.Restore(Realm.KeptPostmarks);
		Line->SetStamps();
	}
}
