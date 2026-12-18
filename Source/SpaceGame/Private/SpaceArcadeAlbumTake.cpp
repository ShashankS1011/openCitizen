#include "SpaceArcadeTake.h"

#include "SpaceArcadePrints.h"
#include "SpaceArcades.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"

// Test cases derive their choices from what is on the actual fitted
// objects. Deliberately try a wrong die first to exercise failed prints.
void FSpaceArcadeTake::Impression(ASpaceGameMode& Game,const FString& Directory)
{
	const auto* Hall=Town->Arcades();
	const auto* Branch=Hall->Find(Plot);
	const auto* By=Game.PlayerCharacter();
	const auto& Card=Game.ArcadeCard();
	const auto& Mark=Route[Leg];
	const auto Side=Mark.Side;
	const int32 Shop=Branch->Shop(Side);
	const int32 Other=Branch->Shop(-Side);
	const FString Suffix=FString::Printf(TEXT("_%d"),Shop+1);
	auto& Menu=Game.Menu();
	if (Waiting>24.) { Error=TEXT("press did not release"); return; }
	if (!IsValid(By) || Hall->PressAt(*Town,*By,Branch)!=Shop || !FSpaceArcadeCard::Valid(Shop) ||
		!Menu.IsOpen() || !Menu.Page().Art || Menu.Page().Title!=TEXT("Makers' Book"))
	{
		Error=TEXT("wrong edition or absent press"); return;
	}
	if (Dwell>.61)
	{
		const FString Names[]={TEXT("plate"),TEXT("smudge"),TEXT("impression"),TEXT("panorama"),
			TEXT("book"),TEXT("next_plate"),TEXT("directions")};
		if (Phase>=0 && Phase<UE_ARRAY_COUNT(Names)) { Photo(Directory,Names[Phase]+Suffix,true); }
	}
	if (Dwell<1.06) { return; }
	auto Pick=[&](const TCHAR* Label,int32 NextPhase)
	{
		if (!Menu.Find(Label))
		{
			Error=FString::Printf(TEXT("missing '%s' in print room %d"),Label,Shop); return false;
		}
		Menu.Pick();
		Dwell=.0;
		Phase=NextPhase;
		return true;
	};
	static const TCHAR* Good[]={TEXT("Quay 04"),TEXT("A paper flower"),TEXT("The night shift"),
		TEXT("Herb cuttings"),TEXT("A fork"),TEXT("Gate 07")};
	static const TCHAR* Bad[]={TEXT("Quay 14"),TEXT("A folded chart"),TEXT("The tea room"),
		TEXT("Glass beads"),TEXT("A crescent"),TEXT("Gate 11")};
	static_assert(UE_ARRAY_COUNT(Good)==FSpaceArcadeCard::Shops && UE_ARRAY_COUNT(Bad)==UE_ARRAY_COUNT(Good));
	if (!Phase)
	{
		if (Card.Printed(Shop))
		{
			if (Menu.Find(Good[Shop])) { Error=TEXT("duplicate print offered"); return; }
			Phase=2; Dwell=.0;
			return;
		}
		const int32 BeforeMask=Card.Album();
		const auto Ticket=Card.Revision();
		if (!Pick(Bad[Shop],1)) { return; }
		if (Card.Album()!=BeforeMask || Card.Revision()!=Ticket || !Menu.Find(Good[Shop]))
		{
			Error=TEXT("incorrect die awarded print or hid the answer"); return;
		}
		++Inks;
		return;
	}
	if (Phase==1)
	{
		const int32 Mask=Card.Album();
		if (!Pick(Good[Shop],2)) { return; }
		if (Card.Album()!=(Mask|(1<<Shop)) || Menu.Find(Good[Shop]))
		{
			Error=TEXT("lost print, or duplicate offered"); return;
		}
		++NewStamps;
		return;
	}
	if (Phase==2)
	{
		if (!Card.Printed(Shop) || Game.Books().Credits()!=Initial-Paid)
		{
			Error=TEXT("print unavailable or charge for a free impression"); return;
		}
		++Printing;
		if (Marks)
		{
			if (Hall->Bookmark.Plot || !bGuided) { Error=TEXT("pin was not followed or not cleared"); return; }
			++Books;
		}
		if (Card.Plates()==6)
		{
			if (!Pick(TEXT("See the panorama"),3)) { return; }
			bPanorama=Menu.Page().Subtitle.Contains(TEXT("Last night train"));
			return;
		}
		if (Menu.Find(TEXT("See the panorama"))) { Error=TEXT("unearned print"); return; }
		Phase=3;
	}
	if (Phase==3)
	{
		Pick(TEXT("Browse the book"),4);
		return;
	}
	if (Phase==4)
	{
		for (int32 J=0;J<6;++J)
		{
			if (!Menu.Find(ArcadePrints::Plate[J].Title)
				|| Menu.Page().Rows[Menu.Cursor()].Right!=(Card.Printed(J) ? TEXT("FILED") : TEXT("FIND")))
			{
				Error=TEXT("album failed to track its collection"); return;
			}
		}
		if ((Id==268 || Id==269) && Printing==1 && !Card.Printed(Other))
		{
			Pick(ArcadePrints::Plate[Other].Title,5);
			return;
		}
		if (!Pick(TEXT("Close the book"),6)) { return; }
	}
	else if (Phase==5)
	{
		if (!Pick(TEXT("Mark the nearest "),6)) { return; }
		if (Hall->Bookmark.Shop!=Other || Hall->Bookmark.Plot!=Plot)
		{
			Error=TEXT("marked the wrong branch"); return;
		}
		++Marks;
	}
	if (Menu.IsOpen()) { Error=TEXT("can't leave the press"); return; }
	Next();
}
