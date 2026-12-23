#include "SpaceArcades.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceFootHud.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceMenu.h"
#include "SpacePaint.h"

namespace ArcadeSlip
{
	static const TCHAR* Exit(FVector SiteM,FVector Local)
	{
		if (SiteM.Y<1703.5 && FMath::Abs(SiteM.X-435.4)<14.)
		{
			if (Local.Z>8.821) { return TEXT("Return down the stairs beside the model."); }
			if (Local.Z>4.7) { return TEXT("Go down the middle stairs to the street."); }
			return TEXT("Go up the street steps, then turn left.");
		}
		if (SiteM.Y<1712. && SiteM.X>421.) { return TEXT("Up the street steps. Look for the green signs."); }
		if (SiteM.Y<1721. && SiteM.X>413.) { return TEXT("Follow the green signs, then turn right."); }
		if (SiteM.Y<1761.) { return TEXT("Turn right at the next green hotel sign."); }
		if (SiteM.X<416.) { return TEXT("Go down the short steps by the hotel."); }
		return TEXT("Give the slip to reception or use the bell.");
	}

	static void Dial(const FSpacePaint& Paint,float X,float Y,double Degrees,bool bReady,bool bGuide)
	{
		const FLinearColor Brass(.883f,.605f,.261f),Paper(.052f,.075f,.098f),Sky(.184f,.801f,.962f);
		Paint.Disc(X,Y,24.f,Brass);
		Paint.Disc(X,Y,21.5f,Paper);
		auto At=[&](double Angle,double Radius)
		{
			const double R=FMath::DegreesToRadians(Angle);
			return FVector2D(X+FMath::Sin(R)*Radius,Y-FMath::Cos(R)*Radius);
		};
		if (bGuide)
		{
			for (int32 I=0;I<12;++I) { Paint.Line(At(I*30.,16.),At(I*30.,19.),Brass,1.5f); }
			Paint.Triangle(At(Degrees,16.),At(Degrees+126.,11.),At(Degrees+180.,5.),Sky);
			Paint.Triangle(At(Degrees,16.),At(Degrees-126.,11.),At(Degrees+180.,5.),FLinearColor::White);
			return;
		}
		for (int32 I=-4;I<=4;++I)
		{
			Paint.Line(At(I*15.,14.),At(I*15.,19.),FMath::Abs(I)==1 ? Sky : Brass,FMath::Abs(I)==1 ? 2.65f : 1.f);
		}
		const FVector2D Pivot(X,Y);
		Paint.Line(Pivot,At(Degrees,17.),bReady ? Sky : FLinearColor::White,2.4f);
		Paint.Line(Pivot,At(128.,10.),Brass,1.7f);
		Paint.Disc(X,Y,2.8f,Brass);
	}
}

void FSpaceArcades::DrawSlip(const ASpaceGameMode& Game,const ASpaceCharacter& By,const FSpacePaint& Paint)
{
	using EStep=FSpaceArcadeCard::EStep;
	const auto* Site=Game.City.Get();
	const auto* Hall=IsValid(Site) && !Site->IsHidden() ? Site->Arcades() : nullptr;
	if (!Hall || Game.Menu().IsOpen() || Game.IntroductionTime>0. || Game.LocalGuide.IsValid()
		|| Game.WalkingGuide.IsValid() || By.IsDown() || By.IsAboard() || By.IsRiding()) { return; }
	const auto& Card=Game.ArcadeCard();
	const auto& Meter=Hall->Machine;
	const auto& Order=Hall->Order;
	if (!Card.Active() && !Order.Pending() && !Meter.Active() && !Hall->Bookmark.Plot) { return; }
	const FVector P=SiteM(*Site,By.InteractionHeadCm());
	const auto* Pilot=Hall->Find(FSpaceArcadeCard::Uptown);
	if (!Pilot) { return; }
	const auto Local=Pilot->FromSite(P);
	const bool bClose=Local.SizeSquared()<145.*145.;
	const double T=Site->GetWorld()->GetAudioTimeSeconds();
	FString Title,Hint;
	double Degrees=-37.;
	bool bReady=false;
	if (Order.Current(Card) && Hall->Current(*Site,By))
	{
		const auto& Ticket=Order.Ticket();
		Title=FString::Printf(TEXT("%s    %d cr"),*SpaceItems::Type(Ticket.Type).Name,Ticket.Price);
		Hint=TEXT("Collect by the window. You pay on pickup.");
	}
	else if (Meter.Active() && !Meter.Returning && Hall->Current(*Site,By))
	{
		if (Meter.Running())
		{
			Degrees=Meter.Needle(T);
			bReady=Meter.InBand(T);
			Title=TEXT("House time");
			Hint=bReady ? TEXT("Set now") : TEXT("Stop between the two blue marks");
		}
		else
		{
			bReady=Meter.Arrived(T);
			Degrees=Meter.Car(T)/Arcade::FMechanism::Span*69.;
			Title=TEXT("The Ridge Line");
			const bool bStamp=Meter.Address==Pilot->Plot && Card.Step()==EStep::Calibrated;
			Hint=bReady ? (bStamp ? TEXT("Collect the slip at the model.") : TEXT("Return the car to Crown Quay."))
				: TEXT("Watch the car arrive at Tern House.");
		}
	}
	else if (Card.Active() && bClose)
	{
		Title=TEXT("Tern House    /    Uptown");
		if (Card.Step()==EStep::Signed)
		{
			Hint=ArcadeSlip::Exit(P,Local);
		}
		else if (Local.SizeSquared2D()>18.*18.)
		{
			Hint=TEXT("Follow the blue signs to Uptown Arcade.");
		}
		else if (Card.Step()==EStep::Issued)
		{
			Hint=Local.Z<4.52 ? TEXT("Middle stairs, then left to the clock studio.")
				: Local.Z>8.59 ? TEXT("The clock studio is one floor down.") : TEXT("Set the dial on the clockmaker's table.");
		}
		else
		{
			Hint=Local.Z<4.52 ? TEXT("Take the middle stairs, then the back stairs.")
				: Local.Z<8.79 ? TEXT("Take the back stairs to the Ridge Line model.") : TEXT("Send the little cable car to Tern House.");
		}
	}
	const bool bGuide=Hint.IsEmpty() && Hall->Bookmark.Plot && Hall->PressHint(*Site,By,Title,Hint,Degrees);
	if (Hint.IsEmpty()) { return; }
	const FLinearColor Ink(.981f,.921f,.749f),Gold(.837f,.586f,.244f),Sky(.462f,.846f,.973f);
	if (!SpaceFootHud::Prior())
	{
		SpaceFootHud::Errand(Paint,By,Title.Replace(TEXT("    /    "),TEXT(", ")).Replace(TEXT("    "),TEXT("   ")),Hint,bReady,Meter.Active() && !Meter.Returning && Hall->Current(*Site,By),
			[&](float MX,float MY) { ArcadeSlip::Dial(Paint,MX,MY,Degrees,bReady,bGuide); });
		return;
	}
	const float Width=FMath::Max(327.f,92.f+FMath::Max(Paint.Measure(Hint,18.f),Paint.Measure(Title,20.f)));
	constexpr float X=36.f,Y=916.f;
	Paint.Rect(X,Y,Width,72.f,FLinearColor(.014f,.036f,.059f,.918f));
	Paint.Rect(X,Y,3.f,72.f,Gold);
	ArcadeSlip::Dial(Paint,X+37.f,Y+36.f,Degrees,bReady,bGuide);
	Paint.Text(Title,X+75.f,Y+9.f,20.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
	Paint.Text(Hint,X+75.f,Y+38.f,18.f,bReady ? Sky : Ink);
}
