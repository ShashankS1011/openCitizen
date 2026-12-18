#include "SpaceGameMode.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"
#include "SpaceSaffronRun.h"
#include "SpaceSite.h"
#include "SpaceTernHouse.h"

namespace TernFolio
{
	using EStudy = FSpaceGuestStay::EStudy;
	using EGuess = FSpaceGuestStay::EGuess;
	struct FPage
	{
		const TCHAR* Title;
		const TCHAR* Question;
		const TCHAR* Inspect;
		const TCHAR* Answers[3];
		const TCHAR* Note;
	};

	static constexpr FPage Leaves[] = {
		{
			TEXT("The reader"), TEXT("What shape is the brass bookmark?"),
			TEXT("Look at the small metal bookmark on the ribbon in the open book by the sitting room window."),
			{ TEXT("A triangle"), TEXT("A circle"), TEXT("A square") },
			TEXT("A pilot left a brass token between these pages for her daughter to find. Look for the tiny tern engraved on the enamel.")
		},{
			TEXT("The surveyor"), TEXT("How many stars are on the finder plate?"),
			TEXT("Look just below the eyepiece. Count the bright four-pointed stars set into the little blue panel."),
			{ TEXT("Two stars"), TEXT("Four stars"), TEXT("Three stars") },
			TEXT("The three stars mark the winter crossing. When the middle one sits between the bridge towers, the first packet leaves the quay.")
		},{
			TEXT("The painter"), TEXT("What is sailing across the canvas?"),
			TEXT("Study the artist's easel by the window. The last coat of paint stands out from the sea."),
			{ TEXT("A boat under sail"), TEXT("A passenger liner"), TEXT("A rowboat") },
			TEXT("The painter scraped away the sails three times before she was happy with the light. What looks like sunshine on the water is bare brass.")
		},{
			TEXT("The cartographer"), TEXT("What marks the harbour mouth?"),
			TEXT("Look at the model between the flowerpot and the window. Follow the dots from the pier to the mouth of the harbour."),
			{ TEXT("A clock tower"), TEXT("Two bridge pylons"), TEXT("A striped lighthouse") },
			TEXT("The old keeper worked two shifts. He tended the light at night, then took the narrow boat across to collect the mail.")
		}
	};

	static const TCHAR* District(const FString& Name)
	{
		if (Name==TEXT("crown_quay")) { return TEXT("Crown Quay"); }
		if (Name==TEXT("hillside_oldtown")) { return TEXT("Hillside Old Town"); }
		return TEXT("Grand Starport");
	}
}

FVector FSpaceTernHouse::StudyAim(int32 Plot, int32 Room)
{
	using namespace TernFolio;
	const double X=Room==201 ? -7.776 : 7.776;
	const double Z=Room==201 ? 4.08 : 8.16;
	switch (FSpaceGuestStay::Salon(Plot,Room))
	{
	case EStudy::Book: return {X-.201,-7.481,Z+.804};
	case EStudy::Telescope: return {X-.362,-6.883,Z+.949};
	case EStudy::Easel: return {X,-7.077,Z+1.413};
	case EStudy::Harbour: return {X,-7.518,Z+.794};
	default: return FVector::ZeroVector;
	}
}

FSpaceTernHouse::FStudy FSpaceTernHouse::NearestStudy(int32 From, FSpaceGuestStay::EStudy Study) const
{
	using namespace TernFolio;
	const auto* Start = Find(From);
	if (!Start || Study==EStudy::Missing) { return {}; }
	const FBranch* Best = nullptr;
	const FVector First = Start->InSite({0.,-8.83,0.});
	double Min = MAX_dbl;
	int32 Room = 0;
	for (const auto& Pair : Branches)
	{
		for (int32 N : {201,302})
		{
			if (FSpaceGuestStay::Salon(Pair.Key,N)!=Study) { continue; }
			const double D = FVector::Dist(First,Pair.Value.InSite({0.,-8.83,0.}));
			if (D<Min) { Best=&Pair.Value; Min=D; Room=N; }
		}
	}
	if (!Best) { return {}; }
	if (Best==Start)
	{
		return {From,Room,0.,FString::Printf(TEXT("Room %d is in this guest house. Check out at reception before asking for a different key."),Room)};
	}
	// Direction relative to this branch's front steps, facing out onto
	// the street. This is a direct bearing, not a route through buildings.
	const auto Local = Start->FromSite(Best->InSite({0.,-8.83,0.}));
	double Bearing = FMath::RadiansToDegrees(FMath::Atan2(-Local.X,-Local.Y-8.83));
	if (Bearing<.0) { Bearing+=360.; }
	constexpr const TCHAR* Way[] = {TEXT("straight ahead"),TEXT("ahead on the right"),TEXT("on the right"),
		TEXT("behind on the right"),TEXT("straight behind you"),TEXT("behind on the left"),
		TEXT("on the left"),TEXT("ahead on the left")};
	const int32 Sector = FMath::RoundToInt(Bearing/45.)%8;
	const FString Range = Min<999. ? FString::Printf(TEXT("%.0f m"),Min) : FString::Printf(TEXT("%.2f km"),Min*.001);
	return {Best->Address,Room,Min,FString::Printf(TEXT("Find this study in %s, room %d. Face the street from this hotel's front steps. The other hotel is %s, %s in a straight line."),
		District(Best->District),Room,Way[Sector],*Range)};
}

void ASpaceGameMode::OpenGuestFolio(ASpaceSite& Place, int32 Address)
{
	using namespace TernFolio;
	const EStudy Study = Stay.CurrentStudy();
	if (Study==EStudy::Missing || Stay.Host()!=Address) { return; }
	TWeakObjectPtr<ASpaceSite> Weak(&Place);
	const auto Valid = [this,Address,Weak,Study]()
	{
		const auto* Here=Weak.Get();
		if (!IsValid(Walker) || !Here || !Here->TernHouse() || Stay.CurrentStudy()!=Study || Stay.Host()!=Address) { return false; }
		const auto Look=Here->TernHouse()->Target(*Here,*Walker);
		return Look.Address==Address && Look.Task==FSpaceTernHouse::ETask::Folio;
	};
	if (!Valid()) { return; }
	GuestNotice.Reset();
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this,Weak,Study,Address,Valid](FSpaceMenuPage& Page)
	{
		if (!Valid())
		{
			Page.Add(TEXT("Close album")).Act=[this]() { MenuStack.Close(); };
			return;
		}
		const auto& Object = Leaves[static_cast<int32>(Study)];
		Page.Title = TEXT("The four brass wings");
		Page.Status = FString::Printf(TEXT("TERN HOUSE    /    %d of 4"),Stay.StampCount());
		const bool Complete = Stay.Stamped(Study);
		Page.Subtitle = Complete ? TEXT("GUEST ALBUM") : Object.Question;
		if (!Complete)
		{
			const unsigned Serial = Stay.Revision();
			for (int32 I=0; I<3; ++I)
			{
				auto& Row = Page.Add(Object.Answers[I]);
				Row.Detail.Title = Object.Title;
				Row.Detail.Kind = TEXT("A BRASS WING    /    LOOK CLOSELY");
				Row.Detail.Body = Object.Inspect;
				Row.Hint = GuestNotice.IsEmpty() ? TEXT("Enter an answer or close the album to look again.") : GuestNotice;
				Row.Act = [this,Valid,Serial,I,Address,Study]()
				{
					if (!Valid()) { MenuStack.Close(); return; }
					const EGuess Guess = Stay.Identify(Serial,Address,Study,I);
					if (Guess==EGuess::TryAgain)
					{
						GuestNotice = TEXT("Have another look by the window. You can try again.");
					}
					else if (Guess==EGuess::Earned)
					{
						GuestNotice = TEXT("Look over the sitting room chairs to see your new stamp.");
						SpaceMechAudio::PlayOneShot(GetWorld(),ESpaceMechSound::ElevatorChimeUp,
							Walker->InteractionHeadCm()+Walker->InteractionAim()*74.,.19f,1.68f);
					}
				};
			}
		}
		GuestAlbumRows(Page,*Weak.Get(),Address,true);
		auto& Last = Page.Add(TEXT("Close album"));
		Last.Hint = Stay.StampCount()==4 ? TEXT("Your print of First Light hangs in every room you take.") :
			TEXT("Collect four stamps for a print of First Light.");
		Last.Act = [this]() { MenuStack.Close(); };
	});
}


ASpaceNpc* FSpaceTernHouse::DeskClerk(const ASpaceSite& Site, int32 Address) const
{
	const auto* Here = Find(Address);
	if (!Here) { return nullptr; }
	const FVector Desk = Site.ToWorld(Here->InSite({.0,.111,.0}));
	for (const auto& Actor : Site.Folk())
	{
		auto* Attendant = Cast<ASpaceNpc>(Actor.Get());
		if (!IsValid(Attendant) || FVector::DistSquared(Desk,Attendant->WorkPost())>61.*61.
			|| Attendant->Trade()!=TEXT("merchant") || !Attendant->CanConverse()) { continue; }
		if (FVector::DistSquared(Desk,Attendant->FloorPoint())<110.*110.) { return Attendant; }
	}
	return nullptr;
}

bool ASpaceGameMode::CanMarkSalon(const ASpaceSite& Place) const
{
	const auto* Run = Place.SaffronRun();
	const bool bOtherGuide = LocalGuide.IsValid() && !GuestRoute.Owns(LocalGuide==GuestClerk,GuideSeconds);
	if (!FSpaceGuestRoute::Offered(bOtherGuide, PersonalCall.IsValid() || Dialogue.Speaker.IsValid(),
		WalkingGuide.IsValid(), JustIntroduced.IsValid() && IntroductionTime>0.,
		Factions.LetterRecipient()!=nullptr || (Run && Run->Progress().Active()))) { return false; }
	for (const auto& Actor : Place.Folk())
	{
		const auto* Neighbour = Cast<ASpaceNpc>(Actor.Get());
		if (IsValid(Neighbour) && (Neighbour->ComingOver() || Neighbour->Leading() || Neighbour->Introducing())) { return false; }
	}
	return true;
}

void ASpaceGameMode::ClearGuestRoute()
{
	if (GuestRoute.Owns(LocalGuide==GuestClerk,GuideSeconds))
	{
		LocalGuide.Reset();
		GuidePath = FGuidePath{};
		GuideSeconds = 0.;
	}
	GuestRoute = FSpaceGuestRoute{};
	GuestClerk.Reset();
}

void ASpaceGameMode::TickGuestRoute(float DeltaSeconds)
{
	const auto* Clerk = GuestClerk.Get();
	const auto* Here = Clerk ? Clerk->BelongsTo() : nullptr;
	if (!GuestRoute.Owns(LocalGuide==GuestClerk,GuideSeconds) || !IsValid(Walker) || !Here
		|| !Here->TernHouse() || !Clerk->CanConverse() || Walker->IsDown() || Walker->IsAboard()
		|| Walker->IsRiding() || Walker->IsSeatedInShip() || Factions.LetterRecipient()
		|| GuideSeconds<=DeltaSeconds || FVector::DistSquared(Walker->GetActorLocation(),Clerk->GetActorLocation())>250000.*250000.)
	{
		ClearGuestRoute();
		return;
	}
	if (FVector::DistSquared(Walker->GetActorLocation(),Clerk->GetActorLocation())<287.*287.
		&& Clerk->ClearToSpeak(*Walker,Walker->InteractionHeadCm()))
	{
		if (!MenuStack.IsOpen())
		{
			Announce(FString::Printf(TEXT("Tern House    Ask for room %d at reception"),GuestRoute.Suite));
		}
		ClearGuestRoute();
		return;
	}
	GuestRoute.Tick(DeltaSeconds);
}

void ASpaceGameMode::GuestAlbumRows(FSpaceMenuPage& Page, ASpaceSite& Place, int32 Address, bool bAtWindow)
{
	using namespace TernFolio;
	const EStudy Study = Stay.CurrentStudy();
	const auto* Office = Place.TernHouse();
	if (!Office || Study==EStudy::Missing || Stay.Host()!=Address) { return; }
	const bool bFree = CanMarkSalon(Place);
	const unsigned Receipt = Stay.Revision();
	const TWeakObjectPtr<ASpaceSite> Weak(&Place);
	for (int32 I=0; I<4; ++I)
	{
		const EStudy Other = static_cast<EStudy>(I);
		const bool Found = Stay.Stamped(Other);
		const auto& Leaf = Leaves[I];
		auto& Row = Page.Add(Leaf.Title,FString(),Found ? TEXT("STAMPED") : Other==Study ? TEXT("HERE") : TEXT("FIND"));
		Row.Detail.Title = Leaf.Title;
		Row.Detail.Kind = TEXT("TERN HOUSE    /    GUEST ALBUM");
		Row.Hint = Stay.StampCount()==4 ? TEXT("Your framed print hangs above the sitting room chairs.") :
			TEXT("Collect four stamps, one in each kind of sitting room, for a print of First Light.");
		if (Found)
		{
			Row.Detail.Body = Leaf.Note;
			if (bAtWindow && Other==Study && !GuestNotice.IsEmpty()) { Row.Hint = GuestNotice; }
			continue;
		}
		if (Other==Study)
		{
			Row.Detail.Body = Leaf.Inspect;
			if (!bAtWindow) { Row.Hint = TEXT("Examine the object by your sitting room window to open the album."); }
			continue;
		}
		const auto Destination = Office->NearestStudy(Address,Other);
		Row.Detail.Body = Destination.Hint;
		if (Destination.Address==Address || !Destination.Address) { continue; }
		const auto Marker = TWeakObjectPtr<ASpaceNpc>(Office->DeskClerk(Place,Destination.Address));
		if (!Marker.IsValid()) { continue; }
		if (!bFree)
		{
			Row.Hint = TEXT("Finish your current visit or errand before marking another stop.");
			continue;
		}
		const bool bClear = GuestRoute.Suite==Destination.Room && GuestClerk==Marker;
		Row.Right = bClear ? TEXT("CLEAR") : TEXT("MARK");
		Row.Detail.Stat(TEXT("Reception"),Marker->Name());
		Row.Hint = bClear ? TEXT("Remove this stop from your directions.") :
			TEXT("Mark the receptionist on your display. Return this key before asking for another one.");
		Row.Act = [this,Weak,Address,Receipt,Marker,Destination,bAtWindow,bClear]()
		{
			auto* Here = Weak.Get();
			if (!IsValid(Walker) || !Here || !Here->TernHouse() || Stay.Revision()!=Receipt || Stay.Host()!=Address)
			{
				MenuStack.Close();
				return;
			}
			const auto Expected = bAtWindow ? FSpaceTernHouse::ETask::Folio : FSpaceTernHouse::ETask::Room;
			const auto At = Here->TernHouse()->Target(*Here,*Walker);
			if (At.Task!=Expected || At.Address!=Address) { MenuStack.Close(); return; }
			if (!CanMarkSalon(*Here)) { return; }
			if (bClear) { ClearGuestRoute(); return; }
			if (!Marker.IsValid() || Here->TernHouse()->DeskClerk(*Here,Destination.Address)!=Marker.Get()
				|| !GuestRoute.Begin(Destination.Room,Destination.Metres)) { return; }
			LocalGuide = GuestClerk = Marker;
			GuidePath = FGuidePath{};
			GuideSeconds = GuestRoute.Seconds;
		};
	}
}
