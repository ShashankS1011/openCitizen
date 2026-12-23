#include "SpaceStreetLife.h"

#include "SpaceCharacter.h"
#include "SpaceFootHud.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpacePaint.h"
#include "SpaceSite.h"

namespace FolioPage
{
	// The archivist's father wrote "our pier" beneath the survey.
	// The press still carries the stroke and its long ruled flourish.
	static void Inscription(const FSpacePaint& P,float X,float Y,FLinearColor Ink)
	{
		struct FPen { float U,V; };
		auto Line=[&](const FPen* Points,int32 Count,float Thickness)
		{
			for (int32 K=1;K<Count;++K)
			{
				const FPen A=Points[K-1],B=Points[K];
				const float Weight=B.V>A.V+1.f ? 1.4f : 1.f;
				P.Line(X+A.U,Y+A.V-.054f*A.U,X+B.U,Y+B.V-.054f*B.U,Ink,Weight*Thickness);
			}
		};
		const FPen First[]={
			{0,16},{6,12},{11,10},{15,10},{16,12},{14,17},{11,20},{7,21},{5,20},{5,17},
			{7,13},{11,10},{13,11},{16,13},{19,13},{23,10},{20,16},{20,20},{23,20},{26,17},
			{31,10},{28,17},{28,20},{31,19},{36,14},{40,9},{39,13},{35,21},{37,16},{41,12},
			{45,10},{48,12},{52,11}};
		const FPen Last[]={
			{56,17},{62,13},{66,10},{61,23},{57,30},{55,31},{56,27},{62,19},{69,12},
			{73,10},{76,11},{76,14},{72,19},{68,21},{65,20},{71,19},{77,16},{83,11},
			{80,17},{80,20},{82,20},{89,16},{94,13},{96,10},{94,9},{91,10},{88,14},
			{87,18},{89,21},{93,20},{100,15},{105,10},{105,12},{101,21},{103,16},
			{107,12},{111,10},{114,12},{117,12},{121,10}};
		const FPen Rule[]={{16,29},{45,26},{73,25},{101,26},{132,24},{106,28}};
		Line(First,UE_ARRAY_COUNT(First),1.53f);
		Line(Last,UE_ARRAY_COUNT(Last),1.53f);
		P.Disc(X+84,Y+.31f,1.87f,Ink);
		Line(Rule,UE_ARRAY_COUNT(Rule),1.05f);
	}

	// The surveyor's plate shows the actual sight line between the public
	// steps, a zebra crossing and the old landing, with the elevated line
	// running diagonally across the water.
	static void Morning(const FSpacePaint& P)
	{
		const FLinearColor Ink(.016f,.057f,.093f),Paper(.917f,.853f,.661f);
		const FLinearColor Leaf(.084f,.249f,.196f),Copper(.686f,.235f,.074f);
		constexpr float X=56.f,Y=258.f,W=469.f;
		P.Rect(X+6,Y+8,W,532.f,FLinearColor(.016f,.024f,.025f,.63f));
		P.Rect(X,Y,W,532.f,Paper);
		P.Rect(X+14,Y+13,W-28,506.f,Ink);
		P.Rect(X+16,Y+15,W-32,502.f,Paper);
		P.Text(TEXT("THE MORNING FOLIO"),X+29,Y+29,33.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
		P.Text(TEXT("ARDEN LIBRARY      /      LANDINGS      /      14"),X+31,Y+78,16.f,Copper);
		P.Rect(X+29,Y+107,W-58,2.f,Ink);
		P.Rect(X+30,Y+122,409.f,189.f,Leaf);
		for (int I=0;I<8;++I)
		{
			const double Phase=.53*I;
			FVector2D Prev(X+31,Y+151+I*18);
			for (int J=1; J<=32; ++J)
			{
				FVector2D B(X+31+J*12.697,Y+151+I*18+5.5*FMath::Sin(Phase+J*.5865));
				P.Line(Prev,B,Paper,.89f);
				Prev=B;
			}
		}
		P.Rect(X+167,Y+155,91,156.f,Ink);
		P.Rect(X+173,Y+159,79,152.f,Paper);
		P.Rect(X+143,Y+171,140,33.f,Paper);
		P.Rect(X+151,Y+177,125,22.f,Ink);
		for (int I=0; I<7; ++I) { P.Rect(X+178,Y+244+I*8,69,3.6f,Ink); }
		P.Line({X+41,Y+267},{X+391,Y+132},Copper,4.7f);
		P.Disc(X+213,Y+201,13,Paper);
		P.Disc(X+213,Y+201,9,Copper);
		P.Text(TEXT("PIER"),X+185,Y+215,17.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
		P.Rect(X+308,Y+231,121,52,Paper);
		P.Text(TEXT("OLD FERRY"),X+319,Y+238,16.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
		P.Text(TEXT("LOW WATER"),X+319,Y+260,13.f,Leaf);
		P.Text(TEXT("Before Archive Way"),X+29,Y+328,24.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
		Inscription(P,X+296,Y+331,Copper);
		P.Text(TEXT("The ferry stopped at our front steps."),X+30,Y+372,18.f,Ink);
		P.Text(TEXT("At low tide the last passengers carried"),X+30,Y+400,18.f,Ink);
		P.Text(TEXT("their shoes across the flats."),X+30,Y+428,18.f,Ink);
		P.Text(TEXT("Filed in the room above the landing"),X+31,Y+478,16.f,Copper);
	}
}

void FSpaceStreetLife::Draw(const ASpaceGameMode& Game,const ASpaceCharacter& By,const FSpacePaint& P)
{
	using namespace StreetVisit;
	const auto* Site=Game.City.Get();
	const auto* Life=IsValid(Site) ? Site->StreetLife() : nullptr;
	if (!Life || Game.Menu().IsOpen() || !Life->Eligible(*Site,By)
		|| Game.IntroductionTime>0. || Game.LocalGuide.IsValid() || Game.WalkingGuide.IsValid()) { return; }
	if (Life->WaitingVisitor.Get()==&By && Life->Posts.IsValidIndex(Life->WaitingAt))
	{
		// Use a second shape as well as colour for the walk indication.
		const auto& Post=Life->Posts[Life->WaitingAt];
		const auto& Light=Life->Network.Signals[Post.Junction];
		const bool Go=Light.Walk(Post.Axis);
		const FLinearColor Ink(.018f,.047f,.076f,.93f),Blue(.33f,.852f,1.f),Orange(1.f,.61f,.219f);
		if (!SpaceFootHud::Prior())
		{
			SpaceFootHud::Errand(P,By,Post.Junction ? TEXT("The Courts") : TEXT("Archive Way"),Go ? TEXT("Crossing open") : TEXT("Wait for blue"),Go,true,[&](float MX,float MY)
			{
				if (!Go) { P.Arc(MX,MY,15,Orange,2.4f); P.Line(MX-7,MY,MX+7,MY,Orange,3.f); return; }
				const float OX=MX-73.f,OY=MY-951.f;
				P.Disc(OX+79,OY+935,4.f,Blue);
				const float Legs[][5]={{77,943,72,955,3.f},{70,945,77,943,2.4f},{77,943,84,950,2.4f},{72,955,82,959,3.f},{82,959,82,970,3.f},{72,955,63,968,3.f}};
				for (const auto& L:Legs) { P.Line(OX+L[0],OY+L[1],OX+L[2],OY+L[3],Blue,L[4]); }
			});
			return;
		}
		P.Rect(36,916,326,72,Ink);
		P.Rect(36,916,4,72,Go ? Blue : Orange);
		if (Go)
		{
			P.Disc(79,935,4.f,Blue);
			P.Line(77,943,72,955,Blue,3.f);
			P.Line(70,945,77,943,Blue,2.4f);
			P.Line(77,943,84,950,Blue,2.4f);
			P.Line(72,955,82,959,Blue,3.f);
			P.Line(82,959,82,970,Blue,3.f);
			P.Line(72,955,63,968,Blue,3.f);
		}
		else
		{
			P.Arc(74,952,15,Orange,2.4f);
			P.Line(67,952,81,952,Orange,3.f);
		}
		P.Text(Post.Junction ? TEXT("The Courts") : TEXT("Archive Way"),109,925,20.f,
			FLinearColor(.93f,.91f,.82f),FSpacePaint::Left,FSpacePaint::Bold);
		P.Text(Go ? TEXT("Crossing open") : TEXT("Waiting for blue"),109,954,18.f,Go ? Blue : Orange);
		return;
	}
	if (Life->Bearer.Get()!=&By) { return; }
	const auto& StopHere=Life->Stop;
	const auto Here=Local(*Site,By.InteractionHeadCm());
	FString Title,Hint;
	if (Life->Which==EDesk::Library)
	{
		switch (StopHere.Page)
		{
		case EIssue::Asked:
			Title=TEXT("Folio delivery");
			if (Here.Y>893.946) { Hint=TEXT("Outside, turn left. Look for the blue van."); }
			else if (Here.X<440.1) { Hint=TEXT("Follow the railing to the Folio shelter."); }
			else
			{
				const double D=Life->Due();
				Hint=D<.01 ? TEXT("Collect the paper from the open hatch.")
					: FString::Printf(TEXT("Wait by the curb. Next van in %.0f m."),D);
			}
			break;
		case EIssue::Bundle:
			Title=TEXT("Fresh paper");
			Hint=Here.Y<899.8 ? TEXT("Return to the library. Stairs on the right.")
				: Here.Z<18.02 ? TEXT("Up the east stairs to the gallery press.") : TEXT("Turn left on the gallery. Pull the lever.");
			break;
		case EIssue::Printing:
			Title=TEXT("Morning edition");
			Hint=TEXT("Hold for the final impression.");
			break;
		case EIssue::Bound:
			if (StopHere.Show>0. && (Here-FVector(432.677,918.815,19.37)).SizeSquared()<4.3*4.3)
			{
				FolioPage::Morning(P);
			}
			return;
		default: return;
		}
	}
	if (Life->Which==EDesk::Tea)
	{
		Title=TEXT("Third Bell");
		if (StopHere.Tasting==ETea::Asked) { Hint=TEXT("Find the scent of rain in the three window tins."); }
		if (StopHere.Tasting==ETea::Tagged)
		{
			const TCHAR* const Tags[]={TEXT("Peel"),TEXT("Moss"),TEXT("Ember")};
			Hint=FString::Printf(TEXT("%s tag    Ask the buyer at the scale."),Tags[StopHere.Aroma]);
		}
	}
	if (Life->Which==EDesk::Dispatch && StopHere.bOrder)
	{
		Title=TEXT("Civic Mail");
		switch (StopHere.Letter)
		{
		case ELetter::Cradle:
			Hint=StopHere.Bin==2 ? TEXT("Highport 6    Pull the white handle.")
				: TEXT("Address the letter to Highport. Six dots.");
			break;
		case ELetter::Ascending: Hint=TEXT("Follow the letter along the glass line."); break;
		case ELetter::Landed: Hint=TEXT("Receipt ready at the street end of the tube."); break;
		case ELetter::Read:
			if (!StopHere.bSent)
			{
				const double D=Life->Due(true);
				if (Here.X>-67. || FMath::Abs(Here.Y-348.025)>2.16)
				{
					Hint=StopHere.bAddress ? TEXT("The mail van stops to the right of the tube.")
						: TEXT("Hand it to the mail van or return to the clerk.");
				}
				else
				{
					Hint=D<.01 ? TEXT("Use the van's open hatch.")
						: FString::Printf(TEXT("Stay on the curb. Civic Mail in %.0f m."),D);
				}
			}
			break;
		default: break;
		}
	}
	if (Hint.IsEmpty()) { return; }
	if (!SpaceFootHud::Prior())
	{
		SpaceFootHud::Errand(P,By,Title,Hint.Replace(TEXT("    "),TEXT("   ")),false,false,[&](float MX,float MY)
		{
			// A plain marker: a ring with its middle lit.
			P.Arc(MX,MY,13.f,FLinearColor(.96f,.97f,1.f,.85f),1.8f);
			P.Disc(MX,MY,4.f,FLinearColor(1.f,.72f,.32f,1.f));
		});
		return;
	}
	const FLinearColor Paper(.94f,.892f,.713f);
	const float W=FMath::Max(363.f,57.f+FMath::Max(P.Measure(Hint,18.f),P.Measure(Title,20.f)));
	P.Rect(36,916,W,72,FLinearColor(.014f,.041f,.081f,.92f));
	P.Rect(36,916,4,72,FLinearColor(.884f,.591f,.172f));
	P.Text(Title,59,925,20.f,Paper,FSpacePaint::Left,FSpacePaint::Bold);
	P.Text(Hint,59,954,18.f,Paper);
}
