#pragma once

#include "CoreMinimal.h"
#include "SpaceArcadeCard.h"

struct FSpacePaint;

namespace ArcadePrints
{
	struct FPlate
	{
		const TCHAR* Shop;
		const TCHAR* Title;
		const TCHAR* Question;
		const TCHAR* Punch[3];
		const TCHAR* Hint;
		const TCHAR* Lines[4];
	};

	// These are the six plates hanging over the stair. The answers are
	// visible beside each press, even when the shopkeeper has gone home.
	inline constexpr FPlate Plate[]={
		{TEXT("Tempo"),TEXT("Tide Table"),TEXT("Which quay is printed on the ferry ticket?"),
			{TEXT("Quay 02"),TEXT("Quay 04"),TEXT("Quay 14")},
			TEXT("Check the band across the top of the ticket."),
			{TEXT("The ferryman did ask why I was buying"),TEXT("a ticket when I had a perfectly good boat."),
			 TEXT("I told him I had to get home after work."),TEXT("You can see the watermark at the fold.")}},
		{TEXT("Selvedge"),TEXT("Every Flight"),TEXT("What's tucked in the pattern book?"),
			{TEXT("A pilot's badge"),TEXT("A folded chart"),TEXT("A paper flower")},
			TEXT("Look at the red folded paper."),
			{TEXT("Before we sewed in the lining, the pilot"),TEXT("asked if I could leave a little room inside"),
			 TEXT("one cuff. The ribbon on this one reads"),TEXT("Come home in time for my birthday.")}},
		{TEXT("Clement"),TEXT("Night Bakers"),TEXT("Who left the last slice?"),
			{TEXT("The night shift"),TEXT("The morning shift"),TEXT("The tea room")},
			TEXT("Check the little sign by the bread."),
			{TEXT("The last slice is so thin it barely holds"),TEXT("its own butter. I left it on the counter"),
			 TEXT("and made a new loaf. I hope those"),TEXT("rascals saved me a heel this time.")}},
		{TEXT("Orchid"),TEXT("Growing Light"),TEXT("What fills the old landing light?"),
			{TEXT("Ribbons"),TEXT("Glass beads"),TEXT("Herb cuttings")},
			TEXT("Look for green shoots over the lamp."),
			{TEXT("We took that first cutting up to Highport"),TEXT("in an old butter tin. It now has the best"),
			 TEXT("view of the sunrise on the entire ring."),TEXT("The pilots pick a few leaves for tea.")}},
		{TEXT("Lucent"),TEXT("Forked Sky"),TEXT("What shape is the blue seam?"),
			{TEXT("A fork"),TEXT("A crescent"),TEXT("A loop")},
			TEXT("Look at the two blue tips."),
			{TEXT("A shard no bigger than a nail clipping"),TEXT("came out of my father's old sieve today."),
			 TEXT("Hold it up to the window and there it is."),TEXT("A river splitting round a little island.")}},
		{TEXT("Trundle"),TEXT("Last Call"),TEXT("Which gate is on the cart?"),
			{TEXT("Gate 11"),TEXT("Gate 07"),TEXT("Gate 17")},
			TEXT("Read the lower row under Highport."),
			{TEXT("The first passengers were two sacks"),TEXT("of onions. By the time that cart got to"),
			 TEXT("the bottom of the hill the sacks were"),TEXT("empty. We sold soup for a week.")}}
	};
	static_assert(UE_ARRAY_COUNT(Plate)==FSpaceArcadeCard::Shops);

	void Draw(const FSpacePaint& Paint,float X,float Y,float W,float H,const FSpaceArcadeCard& Card,
		int32 Piece,bool bPreview,bool bSmudge);
}
