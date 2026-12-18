#include "SpaceStreetLife.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceSite.h"
#include "SpaceStreetLifeSpeech.h"

namespace StreetService
{
	static const FVector Library(430.84,914.91,13.73);
	static const FVector Buyer(-349.88,819.146,23.706);
	static const FVector Clerk(-53.897,350.987,3.706);

	static const TCHAR* Tin(int32 Id)
	{
		const TCHAR* const Labels[]={TEXT("Peel"),TEXT("Moss"),TEXT("Ember")};
		return Labels[Id];
	}
	static const TCHAR* Route(int32 Id)
	{
		const TCHAR* const Labels[]={TEXT("Quay 2"),TEXT("Gallery 4"),TEXT("Highport 6")};
		return Labels[Id];
	}
}

FSpaceStreetLife::EDesk FSpaceStreetLife::Desk(const ASpaceNpc& Person,bool bAtWork) const
{
	const auto* Site=Person.BelongsTo();
	if (!Site || Site->StreetLife()!=this || !bReady) { return EDesk::None; }
	if (bAtWork && (!Person.CanConverse() || (Person.WorkPost()-Person.FloorPoint()).SizeSquared()>96.*96.))
	{
		return EDesk::None;
	}
	const auto Point=Local(*Site,Person.WorkPost());
	if ((Point-StreetService::Library).SizeSquared()<.38*.38) { return EDesk::Library; }
	if ((Point-StreetService::Buyer).SizeSquared()<.38*.38) { return EDesk::Tea; }
	if ((Point-StreetService::Clerk).SizeSquared()<.38*.38) { return EDesk::Dispatch; }
	return EDesk::None;
}

FString FSpaceStreetLife::Greeting(const ASpaceNpc& Person) const
{
	using namespace StreetVisit;
	using namespace SpaceStreetLifeSpeech;
	using Memory=FSpaceStreetBook::EMemory;
	const auto* Game=Person.GetWorld() ? Person.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	const auto Past=Game ? Game->StreetBook : FSpaceStreetBook();
	switch (Desk(Person))
	{
	case EDesk::Library:
		switch (Stop.Page)
		{
		case EIssue::Asked: return Curb;
		case EIssue::Bundle: return Bind;
		case EIssue::Bound: return Reprint;
		default: return Past.Has(Memory::Edition) ? Reprint : Library;
		}
	case EDesk::Tea:
		return Stop.Tasting==ETea::Tasted || (Stop.Tasting==ETea::None && Past.Has(Memory::Blend))
			? MossAgain : Tea;
	case EDesk::Dispatch:
		if (Stop.bAddress || (!Stop.bOrder && Past.Has(Memory::Letter))) { return Home; }
		return Stop.Letter>=ELetter::Landed || (!Stop.bOrder && Past.Has(Memory::Receipt)) ? Receipt : Post;
	default: return {};
	}
}

bool FSpaceStreetLife::AtCounter(const ASpaceSite& Site,const ASpaceCharacter& By,EDesk Place) const
{
	if (Place==EDesk::None || !Eligible(Site,By) || By.IsCarrying() || By.IsInSmartObjectSlot()) { return false; }
	const auto P=Local(Site,By.InteractionHeadCm());
	const auto Target=Place==EDesk::Library ? StreetService::Library : Place==EDesk::Tea ? StreetService::Buyer : StreetService::Clerk;
	const auto D=P-Target;
	const double From=Place==EDesk::Dispatch ? -D.X : -D.Y;
	return D.Z>=.512 && D.Z<2.48 && From>1.21 && D.SizeSquared2D()<3.16*3.16;
}

void FSpaceStreetLife::Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person)
{
	using namespace StreetVisit;
	const auto Place=Desk(Person);
	auto* By=Game.PlayerCharacter();
	const auto* Site=Person.BelongsTo();
	if (!Site || !By || !AtCounter(*Site,*By,Place)) { return; }
	const auto Worker=TWeakObjectPtr<ASpaceNpc>(&Person);
	const auto Revision=Stop.Serial;
	const auto SessionId=Game.ArcadeCard().Session();
	enum class EChoice { Help, Tag, Address, Details };
	auto Offer=[&](const TCHAR* Label,const TCHAR* Tail,EChoice Key,const TCHAR* Text)
	{
		auto& Option=Page.Add(Label,FString(),Tail);
		Option.Act=[&Game,Worker,Place,Revision,Key,Text,SessionId]()
		{
			const auto* Npc=Worker.Get();
			auto* Here=Game.City.Get();
			auto* Visitor=Game.PlayerCharacter();
			if (!Npc || !Visitor || !IsValid(Here) || Here!=Npc->BelongsTo() || Game.Dialogue.Speaker.Get()!=Npc ||
				Game.ArcadeCard().Session()!=SessionId) { return; }
			auto* Life=Here->StreetLife();
			if (!Life || Life->Stop.Serial!=Revision || Life->Desk(*Npc)!=Place || !Life->AtCounter(*Here,*Visitor,Place)) { return; }
			Life->Visit(*Here,*Visitor,Place);
			if (Key==EChoice::Help) { Life->Stop.Ask(Place); }
			if (Key==EChoice::Tag && Life->Stop.Present())
			{
				Game.StreetBook.Remember(FSpaceStreetBook::EMemory::Blend);
			}
			if (Key==EChoice::Address)
			{
				Life->Stop.bAddress=true;
				++Life->Stop.Serial;
				Game.StreetBook.Remember(FSpaceStreetBook::EMemory::Letter);
			}
			Game.Dialogue.About=Place==EDesk::Library ? TEXT("ARDEN LIBRARY") :
				Place==EDesk::Tea ? TEXT("THIRD BELL") : TEXT("LETTER ROOM");
			Game.Respond(Text);
		};
	};
	using namespace SpaceStreetLifeSpeech;
	switch (Place)
	{
	case EDesk::Library:
		if (Stop.Page==EIssue::Bound || (Stop.Page==EIssue::None && Game.StreetBook.Has(FSpaceStreetBook::EMemory::Edition)))
		{
			Offer(TEXT("Who drew the map?"),TEXT("THE PRINT"),EChoice::Details,Last);
		}
		if (Stop.Page==EIssue::Bundle)
		{
			Offer(TEXT("I brought a bundle."),TEXT("THE PRESS"),EChoice::Details,Bind);
		}
		else if (Stop.Page<=EIssue::Asked)
		{
			Offer(TEXT("Can I help with the morning edition?"),TEXT("FOLIO"),EChoice::Help,Stop.Page==EIssue::Asked ? Curb : Issue);
		}
		break;
	case EDesk::Tea:
		if (Stop.Tasting==ETea::Tagged)
		{
			Offer(TEXT("Try this tag."),StreetService::Tin(Stop.Aroma),EChoice::Tag,Stop.Aroma==0 ? Peel : Stop.Aroma==1 ? Moss : Ember);
		}
		else if (Stop.Tasting!=ETea::Tasted)
		{
			Offer(TEXT("Which blend are you looking for?"),TEXT("TASTING"),EChoice::Help,Challenge);
		}
		Offer(TEXT("Why do the tins have no price?"),TEXT("LEAVES"),EChoice::Details,Harvest);
		break;
	case EDesk::Dispatch:
		if (Stop.Letter>=ELetter::Landed || (!Stop.bOrder &&
			(Game.StreetBook.Has(FSpaceStreetBook::EMemory::Receipt) || Game.StreetBook.Has(FSpaceStreetBook::EMemory::Letter))))
		{
			Offer(TEXT("Who is the letter for?"),TEXT("FAMILY"),EChoice::Address,Address);
		}
		if (Stop.Letter==ELetter::Cradle)
		{
			Offer(TEXT("Let me send that letter."),TEXT("AIR MAIL"),EChoice::Help,Letter);
		}
		Offer(TEXT("How far does the tube go?"),TEXT("THE RUN"),EChoice::Details,Relay);
		break;
	default: break;
	}
}

ASpaceSite* FSpaceStreetLife::Focus(const ASpaceCharacter& By,FString& Label)
{
	const auto* Game=By.GetWorld() ? By.GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	auto* Site=Game ? Game->City.Get() : nullptr;
	const auto* Life=IsValid(Site) ? Site->StreetLife() : nullptr;
	if (!Life) { return nullptr; }
	auto Text=Life->Prompt(*Site,By);
	if (Text.IsEmpty()) { return nullptr; }
	Label=MoveTemp(Text);
	return Site;
}

FSpaceStreetLife::FMark FSpaceStreetLife::Target(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	FMark Pick;
	if (!Eligible(Site,By) || By.IsInSmartObjectSlot() || By.IsCarrying()) { return Pick; }
	const auto Head=By.InteractionHeadCm();
	const auto Aim=By.InteractionAim().GetSafeNormal();
	const auto P=Local(Site,Head);
	if (P.Z<3.8 || P.Z>26.67) { return Pick; }
	double Best=-1.;
	auto Try=[&](EUse Kind,FVector Point,double Range,double Align,int32 Id=INDEX_NONE)
	{
		if ((Point-P).SizeSquared()>Range*Range) { return; }
		const FVector D=Site.ToWorld(Point)-Head;
		const double Distance=D.Size();
		const double Cost=Aim.Dot(D.GetSafeNormal());
		if (Distance<6. || Cost<Align || Cost<=Best) { return; }
		const auto End=Head+D*(1.-FMath::Min(.225,11./Distance));
		FCollisionQueryParams Check(SCENE_QUERY_STAT(StreetSight),true,&By);
		if (Site.GetWorld()->LineTraceTestByChannel(Head,End,ECC_Visibility,Check)) { return; }
		Pick={Kind,Id,Point};
		Best=Cost;
	};
	if (P.X>375. && P.X<535. && P.Y>853. && P.Y<926.)
	{
		for (int32 I=0; I<Posts.Num(); ++I) { Try(EUse::Cross,Posts[I].Button,2.721,.942,I); }
		if (P.Y<913.71)
		{
			Try(EUse::Bell,{432.716,913.759,14.994},2.197,.952);
			Try(EUse::Bell,{428.964,913.759,14.994},2.197,.952);
		}
		if (P.Y<918.815 && P.Z>18.23)
		{
			Try(EUse::Print,{432.677,918.608,18.946},2.27,.906);
		}
		if (P.Y>889.56 && Stop.Page<StreetVisit::EIssue::Bundle)
		{
			const auto& Lane=Network.Lanes[0];
			for (int32 I=0; I<static_cast<int32>(Lane.Cars.size()); ++I)
			{
				const auto& Car=Lane.Cars[I];
				if (Car.Open() && !Car.bTaken && Vans[I].Bundle.IsValid() && Vans[I].Bundle->IsVisible())
				{
					Try(EUse::Paper,{443.975,889.181,12.721},2.429,.894,I);
				}
			}
		}
	}
	if (P.X>-363. && P.X<-339. && P.Y>814.124 && P.Y<817. && P.Z>24.)
	{
		for (int K=0; K<3; ++K)
		{
			Try(EUse::Tin,{-355.162-1.178*K,813.724,25.121},2.536,.961,K);
		}
	}
	if (Stop.Letter==StreetVisit::ELetter::Read && !Stop.bSent &&
		P.X>=-70.065 && P.X<-68.25 && FMath::Abs(P.Y-348.025)<2.56 && P.Z<6.22)
	{
		const auto& Lane=Network.Lanes[4];
		for (int32 I=0; I<static_cast<int32>(Lane.Cars.size()); ++I)
		{
			if (Lane.Cars[I].Open() && !Lane.Cars[I].bTaken)
			{
				Try(EUse::Post,{-70.829,348.025,5.207},2.425,.895,I);
			}
		}
	}
	if (P.X>-69. && P.X<-51. && P.Y>339. && P.Y<351. && P.Z<6.54)
	{
		if (P.X<-56.39)
		{
			Try(EUse::Wheel,{-56.411,344.159,5.292},2.51,.949);
			Try(EUse::Send,{-56.437,342.159,5.346},2.514,.947);
		}
		if (Stop.Letter==StreetVisit::ELetter::Landed && P.X<-65.32)
		{
			Try(EUse::Pigeon,{-65.281,343.178,5.296},2.35,.915);
		}
	}
	return Pick;
}

FString FSpaceStreetLife::Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	using namespace StreetVisit;
	const auto Mark=Target(Site,By);
	switch (Mark.Use)
	{
	case EUse::Cross:
	{
		const auto& Post=Posts[Mark.Id];
		const auto& Crossing=Network.Signals[Post.Junction];
		return Crossing.Walk(Post.Axis) ? TEXT("Cross while blue") :
			Crossing.Called[Post.Axis] ? TEXT("Crossing requested") : TEXT("Request crossing");
	}
	case EUse::Bell:
		return Stop.Page==EIssue::None ? TEXT("Request morning edition") : TEXT("Read Folio notice");
	case EUse::Paper: return TEXT("Take bundle from mail van");
	case EUse::Print:
		if (Stop.Page==EIssue::None)
		{
			const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
			if (Game && Game->StreetBook.Has(FSpaceStreetBook::EMemory::Edition)) { return TEXT("Read your archived print"); }
		}
		return Stop.Page==EIssue::Bound ? TEXT("Read morning edition") : Stop.Page==EIssue::Bundle ? TEXT("Pull the press")
			: Stop.Page==EIssue::Printing ? TEXT("Press in use") : TEXT("Read paper order");
	case EUse::Tin: return FString::Printf(TEXT("Open %s tin"),StreetService::Tin(Mark.Id));
	case EUse::Wheel:
		return Stop.Letter==ELetter::Cradle ? FString::Printf(TEXT("Set route    %s"),StreetService::Route(Stop.Bin)) : TEXT("Read destination");
	case EUse::Send:
		return Stop.Letter==ELetter::Cradle ? TEXT("Send letter") :
			Stop.Letter==ELetter::Ascending ? TEXT("In transit") : TEXT("Read dispatch note");
	case EUse::Pigeon: return TEXT("Collect Highport receipt");
	case EUse::Post: return TEXT("Load the Highport letter");
	default: return {};
	}
}

double FSpaceStreetLife::Due(bool bMail) const
{
	const auto& Lane=Network.Lanes[bMail ? 4 : 0];
	double Gap=Lane.Length;
	for (const auto& Car:Lane.Cars)
	{
		if (Car.S==Lane.Stop)
		{
			if (!Car.bTaken && Car.Dwell>1.01) { return .0; }
			continue;
		}
		Gap=FMath::Min(Gap,Lane.Forward(Car.S,Lane.Stop));
	}
	return Gap;
}

bool FSpaceStreetLife::Request(ASpaceSite& Site,ASpaceCharacter& By)
{
	using namespace StreetVisit;
	const auto Mark=Target(Site,By);
	if (Mark.Use==EUse::None) { return false; }
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || Game->Menu().IsOpen()) { return false; }
	ESpaceMechSound Sound=ESpaceMechSound::ElevatorLatch;
	float Rate=1.104f;
	FString Message;
	switch (Mark.Use)
	{
	case EUse::Cross:
	{
		const auto& Face=Posts[Mark.Id];
		auto& Phase=Network.Signals[Face.Junction];
		Phase.Call(Face.Axis);
		LastRequest=Mark.Id;
		++RequestCount;
		const bool bWalk=Phase.Walk(Face.Axis);
		WaitingAt=Mark.Id;
		WaitingVisitor=&By;
		bInvited=bWalk;
		Message=bWalk ? TEXT("Blue walker    Crossing open") : TEXT("Request received    Wait for the blue walker");
		Sound=bWalk ? ESpaceMechSound::ElevatorChimeUp : ESpaceMechSound::ElevatorChimeDown;
		break;
	}
	case EUse::Bell:
		Visit(Site,By,EDesk::Library);
		Stop.Ask(EDesk::Library);
		Message=Stop.Page==EIssue::Asked ? TEXT("Folio van    Outside, to the left as you leave")
			: Stop.Page==EIssue::Bundle ? TEXT("Take the fresh paper to the gallery press") : TEXT("Read your print in the gallery");
		Sound=ESpaceMechSound::ElevatorChimeUp;
		break;
	case EUse::Paper:
	{
		auto& Car=Network.Lanes[0].Cars[Mark.Id];
		if (Stop.Page>=EIssue::Bundle || !Car.Load()) { return false; }
		Visit(Site,By,EDesk::Library);
		Stop.Pickup();
		Vans[Mark.Id].Bundle->SetVisibility(false);
		Rate=.837f;
		Message=TEXT("Fresh paper    Take it to the gallery press");
		break;
	}
	case EUse::Print:
		Visit(Site,By,EDesk::Library);
		if (Stop.Page==EIssue::None && Game->StreetBook.Has(FSpaceStreetBook::EMemory::Edition))
		{
			Stop.Page=EIssue::Bound;
			++Stop.Serial;
		}
		if (!Stop.Print())
		{
			if (Stop.Page==EIssue::Printing) { return true; }
			Stop.Ask(EDesk::Library);
			Message=TEXT("Out of paper    Take a bundle from the Folio van");
			Sound=ESpaceMechSound::DoorDenied;
			break;
		}
		if (Stop.Page==EIssue::Printing)
		{
			Message=TEXT("Printing the morning edition");
			Sound=ESpaceMechSound::ShipHydraulicActuate;
			Rate=1.296f;
		}
		break;
	case EUse::Tin:
	{
		Visit(Site,By,EDesk::Tea);
		Stop.Taste(Mark.Id);
		static const TCHAR* const Notes[]={
			TEXT("Peel    Bitter orange and warm sugar"),
			TEXT("Moss    Wet stone, crushed green stems, cool rain"),
			TEXT("Ember    Pear smoke and malt")};
		Message=Notes[Mark.Id];
		Rate=1.557f;
		break;
	}
	case EUse::Wheel:
		Visit(Site,By,EDesk::Dispatch);
		if (Stop.Letter!=ELetter::Cradle)
		{
			Message=TEXT("Highport    Letter has left the dispatch desk");
			break;
		}
		Stop.Ask(EDesk::Dispatch);
		if (!Stop.Turn()) { return true; }
		Rate=.937f+.173f*Stop.Bin;
		Message=FString::Printf(TEXT("Tube set for %s"),StreetService::Route(Stop.Bin));
		break;
	case EUse::Send:
		Visit(Site,By,EDesk::Dispatch);
		if (Stop.Letter==ELetter::Ascending) { return true; }
		if (Stop.Letter>=ELetter::Landed)
		{
			Message=Stop.Letter==ELetter::Read ? TEXT("Receipt collected    The clerk knows the rest")
				: TEXT("Collect the tube receipt by the street");
			break;
		}
		if (Stop.Dial>.0) { return true; }
		if (Stop.Launch())
		{
			Sound=ESpaceMechSound::PowerBootChime;
			Message=TEXT("Letter away    Follow the tube outside");
		}
		else
		{
			Sound=ESpaceMechSound::DoorDenied;
			Message=TEXT("Address mismatch    Select Highport 6 on the brass dial");
		}
		break;
	case EUse::Pigeon:
		if (!Stop.Read()) { return false; }
		Game->StreetBook.Remember(FSpaceStreetBook::EMemory::Receipt);
		Sound=ESpaceMechSound::ElevatorChimeUp;
		Message=TEXT("Receipt collected    Load it at the curb or leave it with the clerk");
		break;
	case EUse::Post:
	{
		auto& Van=Network.Lanes[4].Cars[Mark.Id];
		if (!Van.Load() || !Stop.Dispatch()) { return false; }
		Message=TEXT("On the way to Highport    Ask the clerk who it is for");
		Sound=ESpaceMechSound::DoorSlideOpen;
		Rate=1.384f;
		break;
	}
	default: return false;
	}
	if (!Message.IsEmpty()) { Game->Announce(Message); }
	SpaceMechAudio::PlayOneShot(Site.GetWorld(),Sound,Site.ToWorld(Mark.Point),.157f,Rate);
	UE_LOG(LogTemp,Display,TEXT("[street-life] use=%d mark=%d issue=%d tea=%d route=%d air=%d"),
		int32(Mark.Use),Mark.Id,int32(Stop.Page),Stop.Aroma,Stop.Bin,int32(Stop.Letter));
	return true;
}
