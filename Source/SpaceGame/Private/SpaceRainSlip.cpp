#include "SpaceRainHouse.h"

#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceFootHud.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpacePaint.h"

namespace RainSlip
{
	// The same three motifs are inlaid on the order pins, the water
	// clock and each tap. Shape and text identify them without colour.
	static void Badge(const FSpacePaint& Paint,int32 Outlet,float X,float Y)
	{
		const FLinearColor Face[]={FLinearColor(.018f,.073f,.238f),FLinearColor(.297f,.037f,.025f),FLinearColor(.014f,.153f,.102f)};
		const FLinearColor Cream(.987f,.838f,.582f),Gold(.655f,.358f,.142f);
		Paint.Disc(X,Y,24.f,Gold);
		Paint.Disc(X,Y,22.f,Face[Outlet]);
		const auto P=[X,Y](double A,double B) { return FVector2D(X+A,Y-B); };
		if (!Outlet)
		{
			for (int I=-1; I<2; ++I)
			{
				const double Mid=I*9.,H=I ? 10. : 15.;
				Paint.Triangle(P(Mid-3.4,0.),P(Mid,H),P(Mid+3.4,0.),Cream);
				Paint.Triangle(P(Mid-3.4,0.),P(Mid,-H),P(Mid+3.4,0.),Cream);
			}
			Paint.Line(P(-11.,-14.),P(11.,-14.),Gold,1.4f);
			Paint.Line(P(-11.,14.),P(11.,14.),Gold,1.4f);
		}
		else if (Outlet==1)
		{
			Paint.Disc(X,Y+4.f,10.9f,Cream);
			Paint.Triangle(P(-4.,3.),P(.38,16.),P(9.7,1.1),Cream);
			Paint.Triangle(P(-11.,.0),P(-6.,7.),P(4.1,2.),Cream);
			Paint.Triangle(P(-5.8,-12.4),P(.8,1.7),P(5.9,-12.4),Gold);
		}
		else
		{
			for (int I=-1;I<=1;++I)
			{
				const double K=I*.96;
				const auto Tip=P(16.*K,I ? 8.6 : 16.);
				const auto A=P(K*10.-3.8,I ? 2.5 : 8.3);
				const auto B=P(K*10.+3.8,I ? 5.1 : 8.3);
				Paint.Triangle(P(0.,0.),A,B,Cream);
				Paint.Triangle(B,A,Tip,Cream);
			}
			Paint.Line(P(0.,1.),P(0.,-13.),Cream,2.f);
			Paint.Line(P(-7.,-14.),P(7.,-14.),Gold,2.5f);
		}
	}

	static void Fill(const FSpacePaint& Paint,const Rain::Meter& Job,float X,float Y,float Wide)
	{
		const FLinearColor Good(.153f,.956f,.792f),Blue(.461f,.743f,1.f),Clay(.992f,.581f,.276f);
		const float Scale=Wide/static_cast<float>(Rain::Capacity);
		const float Mark=X+Scale*Job.Ticket.Measures;
		const float Band=Scale*static_cast<float>(Rain::Window);
		const FLinearColor Tint=Job.CanClose() ? Good : Job.Level>Job.Ticket.Measures ? Clay : Blue;
		Paint.Rect(X,Y,Wide,7.f,FLinearColor(.134f,.142f,.145f));
		Paint.Rect(Mark-Band,Y-1.f,Band*2.f,9.f,FLinearColor(.054f,.409f,.293f));
		Paint.Rect(X,Y,Scale*static_cast<float>(Job.Level),7.f,Tint);
		for (int I=1;I<=5;++I)
		{
			const float Top=I==Job.Ticket.Measures ? 4.f : 1.f;
			Paint.Rect(X+I*Scale-1.f,Y-Top,2.f,7.f+Top*2.f,I==Job.Ticket.Measures ? Good : FLinearColor(.034f,.047f,.052f));
		}
	}
}

FString FSpaceRainHouse::NextRoom(const ASpaceSite& Site,FVector HouseM,double T) const
{
	using Rain::EStep;
	using Rain::EPost;
	const bool bOnRoof=HouseM.Z>4.04;
	const bool bInStore=HouseM.Z<-.4;
	switch (Meter.Step)
	{
	case EStep::Issued:
		if (T<Meter.WetAt+Rain::DrainDuration) { return TEXT("Let the glass drain"); }
		if (!Meter.Selected())
		{
			return bInStore || bOnRoof ? TEXT("Water clock on the middle floor")
				: HouseM.Y<10. ? TEXT("Set the clock across the bridge") : TEXT("Set the brass hand by the bridge");
		}
		if (!bInStore)
		{
			return HouseM.Y<10. && !bOnRoof ? TEXT("Cross the bridge, go downstairs") : TEXT("Take the stairs to the basins");
		}
		return FString::Printf(TEXT("Close at %d on the glass"),Meter.Ticket.Measures);
	case EStep::Drawing:
		return Meter.CanClose() ? TEXT("Close now") : Meter.Level>Meter.Ticket.Measures
			? TEXT("Over the mark") : FString::Printf(TEXT("%.1f of %d"),Meter.Level,Meter.Ticket.Measures);
	case EStep::Measured:
		return bInStore ? TEXT("Seal press past the scales") : TEXT("Cool room on the lower floor");
	case EStep::Sealed:
	case EStep::Delivered:
	{
		const auto To=Meter.Step==EStep::Delivered ? EPost::Server : Meter.Ticket.Recipient();
		const bool bHere=To==EPost::Server ? bOnRoof : To==EPost::Potter ? bInStore : !bInStore && !bOnRoof;
		if (bHere && !Attendant(Site,To))
		{
			return To==EPost::Weaver ? TEXT("Leave in the daybook")
				: To==EPost::Potter ? TEXT("Leave by the scales")
				: Meter.Step==EStep::Delivered ? TEXT("Your tea is on the tray") : TEXT("Leave on the tea tray");
		}
		if (To==EPost::Weaver) { return TEXT("Weaver in the middle loft"); }
		if (To==EPost::Potter) { return TEXT("Potter by the lower scales"); }
		return Meter.Step==EStep::Delivered ? TEXT("Free tea on the roof") : TEXT("Wind Tea on the roof");
	}
	default: return {};
	}
}

void FSpaceRainHouse::DrawSlip(const ASpaceGameMode& Game,const ASpaceCharacter& By,const FSpacePaint& Paint)
{
	static const bool bHide=FParse::Param(FCommandLine::Get(),TEXT("HideWaterSlip"));
	if (bHide || Game.Menu().IsOpen() || Game.IntroductionTime>0. || Game.WalkingGuide.IsValid()
		|| Game.LocalGuide.IsValid() || By.IsDown() || By.IsRiding() || By.IsAboard()) { return; }
	for (const ASpaceSite* Site:Game.HelionExtraSites)
	{
		if (!IsValid(Site)) { continue; }
		const auto* House=Site->RainHouse();
		if (!House || !House->Meter.Active() || !House->SamePilot(*Site,By)) { continue; }
		const auto& Job=House->Meter;
		const double T=Site->GetWorld()->GetAudioTimeSeconds();
		const auto Direction=House->NextRoom(*Site,Local(*Site,By.InteractionHeadCm()),T);
		const auto Title=House->TicketText();
		if (!SpaceFootHud::Prior())
		{
			float Seen=0.f;
			SpaceFootHud::Errand(Paint,By,Title,Direction,Job.CanClose(),Job.Opening(),
				[&](float MX,float MY) { RainSlip::Badge(Paint,Job.Ticket.Outlet,MX,MY); },&Seen);
			if (Job.Opening() && Seen>.5f) { RainSlip::Fill(Paint,Job,SpaceFootHud::ErrandX+58.f,SpaceFootHud::ErrandY+62.f,240.f); }
			return;
		}
		// Clear of the subtitle and health bands. A narrow glazed scale
		// replaces the second line's empty space while the valve runs.
		const FLinearColor Ink(.963f,.879f,.716f),Brass(.776f,.451f,.187f),Paper(.041f,.026f,.017f,.916f);
		const float Width=FMath::Max(356.f,94.f+Paint.Measure(Direction,18.f));
		constexpr float X=36.f,Y=916.f;
		Paint.Rect(X,Y,Width,72.f,Paper);
		Paint.Rect(X,Y,3.f,72.f,Brass);
		RainSlip::Badge(Paint,Job.Ticket.Outlet,X+37.f,Y+36.f);
		const float Left=X+75.f;
		Paint.Text(Title,Left,Y+9.f,20.f,Ink,FSpacePaint::Left,FSpacePaint::Bold);
		Paint.Text(Direction,Left,Y+38.f,18.f,Job.CanClose() ? FLinearColor(.402f,1.f,.898f) : Ink);
		if (Job.Opening()) { RainSlip::Fill(Paint,Job,Left+143.f,Y+46.f,Width-236.f); }
		else
		{
			// The narrow end of the slip receives a wax impression when
			// the player has used the press in the cool room.
			const bool Sealed=Job.Step==Rain::EStep::Sealed || Job.Step==Rain::EStep::Delivered;
			if (Sealed)
			{
				const float Center=X+Width-27.f;
				Paint.Disc(Center,Y+20.f,13.f,FLinearColor(.339f,.028f,.012f));
				for (int I=0;I<6;++I)
				{
					const float Arc=I*UE_PI/3.f;
					Paint.Disc(Center+FMath::Cos(Arc)*6.f,Y+20.f+FMath::Sin(Arc)*6.f,2.45f,Brass);
				}
			}
		}
		return;
	}
}
