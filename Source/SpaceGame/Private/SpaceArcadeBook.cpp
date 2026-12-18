#include "SpaceArcades.h"

#include "Engine/World.h"
#include "SpaceArcadePrints.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceMenu.h"

namespace ArcadeBook
{
	struct FLeaf
	{
		bool bSpoiled=false;
		bool bAlbum=false;
		int32 Page=INDEX_NONE;
	};
}

bool FSpaceArcades::OpenBook(ASpaceSite& Site,ASpaceCharacter& By,const FBranch& At)
{
	const int32 Shop=PressAt(Site,By,&At);
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || Game->Menu().IsOpen() || !FSpaceArcadeCard::Valid(Shop)) { return false; }
	const int32 Plot=At.Plot;
	const unsigned Session=Game->ArcadeCard().Session();
	const TWeakObjectPtr<ASpaceSite> Weak(&Site);
	const TWeakObjectPtr<ASpaceCharacter> Visitor(&By);
	const auto Leaf=MakeShared<ArcadeBook::FLeaf>();
	auto AtPress=[Weak,Visitor,Game,Plot,Shop,Session]() -> FSpaceArcades*
	{
		auto* Now=Visitor.Get();
		auto* Here=Weak.Get();
		if (!Here || !Here->Arcades() || !Now || Game->PlayerCharacter()!=Now
			|| Session!=Game->ArcadeCard().Session() || Game->City.Get()!=Here) { return nullptr; }
		auto* Hall=Here->Arcades();
		const auto* Branch=Hall->Present(*Here,*Now);
		return Branch && Branch->Plot==Plot && Hall->PressAt(*Here,*Now,Branch)==Shop ? Hall : nullptr;
	};

	Game->MenuOpenedFrame=GFrameCounter;
	Game->Menu().Open([Game,AtPress,Visitor,Weak,Leaf,Shop,Plot](FSpaceMenuPage& Page)
	{
		using EProof=FSpaceArcadeCard::EProof;
		using namespace ArcadePrints;
		auto* Hall=AtPress();
		auto Leave=[Game]() { Game->Menu().Close(); };
		if (!Hall || !Weak.IsValid() || !Visitor.IsValid())
		{
			Page.Add(TEXT("Leave press")).Act=Leave;
			return;
		}
		const auto& Card=Game->ArcadeCard();
		const unsigned Serial=Card.Revision();
		const int32 Filled=Card.Plates();
		const auto& Entry=Plate[Shop];
		const bool Complete=Filled==FSpaceArcadeCard::Shops;
		const bool Print=!Leaf->bAlbum && !Card.Printed(Shop);
		const bool Browse=Leaf->bAlbum && Leaf->Page==INDEX_NONE;
		const int32 Focus=Leaf->bAlbum && !Browse ? Leaf->Page : Shop;
		const auto* Place=Hall->Find(Plot);
		const bool Smudged=Leaf->bSpoiled && Print;
		Page.Title=TEXT("Makers' Book");
		Page.Status=FString::Printf(TEXT("%d / 6    PRINTS"),Filled);
		Page.Glyph=TEXT("plate");
		Page.Accent=FLinearColor(.968f,.67f,.368f);
		Page.Subtitle=FString::Printf(TEXT("%s    /    %s Arcade    /    Free impressions"),Entry.Shop,*Place->Title);
		Page.Art=[Card,Focus,Browse,Smudged,Print,Complete](const FSpacePaint& Paint,float X,float Y,float W,float H,int32 Cursor)
		{
			const int32 Show=Browse && Cursor>=0 && Cursor<(Complete ? 7 : 6) ? Cursor : Focus;
			Draw(Paint,X,Y,W,H,Card,Show,Print,Smudged);
		};

		auto BrowseAll=[Leaf]() { Leaf->bAlbum=true; Leaf->Page=INDEX_NONE; };
		if (Print)
		{
			Page.Heading(Entry.Question);
			for (int32 Die=0;Die<3;++Die)
			{
				auto& Row=Page.Add(Entry.Punch[Die],FString(),TEXT("PRESS"));
				Row.Hint=Smudged ? Entry.Hint : TEXT("Match the die to the keepsake beside the press.");
				Row.Act=[AtPress,Game,Weak,Leaf,Visitor,Shop,Serial,Die]()
				{
					auto* Current=AtPress();
					if (!Current) { Game->Menu().Close(); return; }
					const auto Result=Game->GalleryCard.Print(Shop,Die,Serial);
					if (Result==EProof::Stale) { Game->Menu().Close(); return; }
					Leaf->bSpoiled=Result==EProof::Wrong;
					if (Result==EProof::Fresh && Current->Bookmark.Shop==Shop) { Current->Bookmark=FBookmark{}; }
					const FVector Sound=Visitor->InteractionHeadCm()+Visitor->InteractionAim()*109.;
					SpaceMechAudio::PlayOneShot(Weak->GetWorld(),ESpaceMechSound::ElevatorLatch,Sound,.183f,
						Leaf->bSpoiled ? .78f : 1.52f);
					UE_LOG(LogTemp,Display,TEXT("[arcade] print=%d die=%d fit=%d album=%d"),Shop,Die,!Leaf->bSpoiled,Game->GalleryCard.Album());
				};
			}
			Page.Add(TEXT("Browse the book")).Act=BrowseAll;
		}
		else if (Browse)
		{
			for (int32 J=0;J<(Complete ? 7 : 6);++J)
			{
				const bool Whole=J==6;
				const auto* Caption=Whole ? TEXT("After Last Call") : Plate[J].Title;
				const auto* Seal=Whole ? TEXT("PANORAMA") : Card.Printed(J) ? TEXT("FILED") : TEXT("FIND");
				auto& Row=Page.Add(Caption,Whole ? TEXT("") : Plate[J].Shop,Seal);
				Row.Hint=Whole ? TEXT("All six plates make a seventh picture.") : Card.Printed(J)
					? TEXT("Read the note from the maker.") : TEXT("Find a nearby copy of this workshop.");
				Row.Act=[Leaf,J]() { Leaf->Page=J; };
			}
			Page.Add(TEXT("Return to the press")).Act=[Leaf]() { Leaf->bAlbum=false; };
		}
		else
		{
			if (Focus==6)
			{
				Page.Heading(TEXT("A seventh picture"));
				Page.Subtitle=TEXT("Meridian    /    All six presses    /    Last night train");
			}
			else if (!Card.Printed(Focus))
			{
				const auto Here=FSpaceArcades::SiteM(*Weak,Visitor->GetActorLocation());
				if (const auto* Local=Hall->NearestPress(Here,Focus))
				{
					const FString Label=FString::Printf(TEXT("Mark the nearest %s press"),Plate[Focus].Shop);
					const bool bHere=Local->Plot==Plot;
					const auto* Wing=Local->Left==Focus ? TEXT("left") : TEXT("right");
					const auto D=(Here-Local->InSite({.0,-9.8,.0})).Size2D();
					auto& Row=Page.Add(Label,FString(),bHere ? TEXT("HERE") : FString::Printf(TEXT("%.0f m"),D));
					Row.Hint=FString::Printf(TEXT("%s Arcade    First floor, %s from the street."),*Local->Title,Wing);
					Row.Act=[AtPress,Game,Weak,Visitor,Focus]()
					{
						if (auto* Current=AtPress()) { Current->VisitPress(*Weak,*Visitor,Focus); }
						Game->Menu().Close();
					};
				}
			}
			else
			{
				Page.Heading(FString::Printf(TEXT("%02d    %s"),Focus+1,Plate[Focus].Title));
				Page.Subtitle=FString::Printf(TEXT("A note from %s    /    Printed in Meridian"),Plate[Focus].Shop);
				if (Complete)
				{
					Page.Add(TEXT("See the panorama")).Act=[Leaf]() { Leaf->bAlbum=true; Leaf->Page=6; };
				}
			}
			Page.Add(TEXT("Browse the book")).Act=BrowseAll;
			if (Leaf->bAlbum) { Page.Add(TEXT("Return to the press")).Act=[Leaf]() { Leaf->bAlbum=false; }; }
		}
		if (Hall->Bookmark.Plot)
		{
			Page.Add(TEXT("Remove my mark")).Act=[AtPress]()
			{
				if (auto* Current=AtPress()) { Current->Bookmark=FBookmark{}; }
			};
		}
		Page.Add(TEXT("Close the book")).Act=Leave;
	});
	return true;
}
