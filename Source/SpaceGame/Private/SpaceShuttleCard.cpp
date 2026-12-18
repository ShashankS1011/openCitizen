#include "SpaceShuttle.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpacePaint.h"
#include "SpaceShip.h"
#include "SpaceShuttleChart.h"
#include "SpaceSite.h"

namespace StarlingCard
{
	constexpr const TCHAR* Title=TEXT("SKYLARK    /    SEAT 01");
	using FP=FSpacePaint;

	// Two ink plates on warm stock. The blue station and the red tower
	// mirror the postmarks on the proof hanging outside both sorting rooms.
	static const FLinearColor Stock(.904f,.812f,.621f,1.f);
	static const FLinearColor Blue(.014f,.101f,.219f,1.f);
	static const FLinearColor Letter(.008f,.041f,.106f,1.f);
	static const FLinearColor Clay(.486f,.056f,.017f,1.f);
	static const FLinearColor Water(.148f,.358f,.483f,1.f);

	static void AirMail(const FP& P,float X,float Y,int32 Count)
	{
		for (int I=0; I<Count; ++I)
		{
			const auto& Ink=I%2 ? Blue : Clay;
			const float U=X+I*23;
			P.Triangle({U,Y+7.},{U+6.,Y},{U+18.,Y},Ink);
			P.Triangle({U,Y+7.},{U+18.,Y},{U+12.,Y+7.},Ink);
		}
	}

	static void Route(const FP& Paint,float X,float Y,float W,float H,double Progress,
		double LeftM,const FString& Arrival,bool bUp)
	{
		const float Scale=FMath::Min(W/552.f,H/646.f);
		const FVector2D Corner(X+(W-552.f*Scale)*.5f,Y+(H-646.f*Scale)*.5f);
		const FP P(Paint.Canvas,Paint.Unit*Scale,Paint.Origin+Corner*Paint.Unit);
		P.Rect(0,0,552,646,Stock);
		AirMail(P,26,18,22);
		AirMail(P,26,621,22);
		P.Text(TEXT("STARLING POST"),25,47,27,Blue,FP::Left,FP::Bold,131);
		P.Text(TEXT("03"),524,34,46,Clay,FP::Right,FP::Mono);
		P.Text(TEXT("ARDEN    /    AIR MAIL"),26,86,15,Letter,FP::Left,FP::Bold,124);
		P.Line(26,121,526,121,Blue,2.f);
		P.Line(26,125,526,125,Blue,1.f);
		// The ring and transfer platform.
		P.Arc(93,220,45,Blue,3.f);
		P.Arc(93,220,39,Blue,1.f);
		P.Arc(93,220,33,Blue,6.f,-16.f,141.f);
		P.Arc(93,220,33,Blue,6.f,164.f,321.f);
		P.Line(93,185,93,256,Blue,3.f);
		P.Line(33,220,153,220,Blue,5.f);
		P.Rect(80,211,26,18,Blue);
		P.Rect(86,216,14,8,Stock);
		for (int U : {52,109})
		{
			P.Rect(U,213,25,14,Blue);
			for (int J=0; J<4; ++J) { P.Rect(U+3+J*6,214,1,12,Stock); }
		}
		P.Text(TEXT("HIGHPORT"),164,182,25,Blue,FP::Left,FP::Bold,49);
		P.Text(TEXT("Rim Transfer"),165,216,19,Letter);
		// Harbour, towers and the lantern on top of the lift.
		P.Arc(454,408,50,Clay,2.f,-76.f,76.f);
		P.Rect(437,385,24,47,Clay);
		P.Triangle({437,385},{449,372},{461,385},Clay);
		P.Rect(448,365,2,15,Clay);
		P.Rect(464,403,24,29,Clay);
		P.Rect(471,396,11,21,Clay);
		P.Rect(419,413,15,19,Clay);
		for (int I=0; I<4; ++I)
		{
			P.Rect(441,391+I*10,5,5,Stock); P.Rect(452,391+I*10,5,5,Stock);
			P.Line(402+I*6,437+I*7,509-I*7,437+I*7,Water,I%2 ? 1.f : 3.f);
		}
		P.Text(TEXT("MERIDIAN"),381,391,25,Clay,FP::Right,FP::Bold,49);
		P.Text(TEXT("Capital Quay"),381,425,19,Letter,FP::Right);
		// The drop common to both directions follows the moving ship. The
		// top and bottom marks are external to the sealed pressure gates.
		auto Path=[](double S)
		{
			const double B=1.-S;
			return FVector2D(93.+361.*S,284.+58.*S+58.*B*S+21.*S*S*S);
		};
		for (int J=0; J<=32; ++J)
		{
			const float S=float(J)/32.f;
			const auto Pt=Path(S);
			P.Disc(Pt.X,Pt.Y,J%4==0 ? 2.91f : 1.42f,J<=16 ? Blue : Clay);
		}
		const auto Here=Path(FMath::Clamp(Progress,0.,1.));
		const auto Axis=(Path(Progress+.012)-Path(Progress-.012)).GetSafeNormal()*(bUp ? -1. : 1.);
		const auto Across=FVector2D(-Axis.Y,Axis.X);
		P.Disc(Here.X,Here.Y,22,Stock);
		P.Arc(Here.X,Here.Y,22,Letter,1.5f);
		P.Triangle(Here+Axis*16.,Here-Axis*11.+Across*11.,Here-Axis*5.,Blue);
		P.Triangle(Here+Axis*16.,Here-Axis*5.,Here-Axis*11.-Across*11.,Clay);
		P.Line(26,504,526,504,Blue,1.f);
		P.Line(26,508,526,508,Blue,2.f);
		P.Text(TEXT("DISTANCE TO GATE"),26,529,16,Blue,FP::Left,FP::Bold,70);
		P.Text(TEXT("ARRIVAL   /   LOCAL"),525,529,16,Blue,FP::Right,FP::Bold,70);
		P.Text(LeftM>=1000. ? FString::Printf(TEXT("%.1f km"),LeftM*.001)
			: FString::Printf(TEXT("%.0f m"),LeftM),25,556,34,Letter,FP::Left,FP::Mono);
		P.Text(Arrival,526,556,34,Letter,FP::Right,FP::Mono);
	}

	static Starling::V Metres(const FVector& R) { return {R.X*.01,R.Y*.01,R.Z*.01}; }
}

bool FSpaceShuttle::AtDial(const ASpaceCharacter& By) const
{
	if (!Run.Travelling() || Guest.Get()!=&By || !Owns(By.ActiveSmartObjectClaim())) { return false; }
	const auto Frame=Vessel();
	const auto Point=Frame.InverseTransformPositionNoScale(By.InteractionHeadCm());
	const auto Gaze=Frame.InverseTransformVectorNoScale(By.InteractionAim());
	return Starling::Reading(Run,StarlingCard::Metres(Point),{Gaze.X,Gaze.Y,Gaze.Z});
}

void FSpaceShuttle::PadControls(const ASpaceCharacter& By,double Dt,double& Yaw,double& Pitch,bool& Use) const
{
	if (bAway || !Car.IsValid()) { return; }
	const bool Rider=Guest.Get()==&By && Owns(By.ActiveSmartObjectClaim());
	if (!Rider && !By.IsFocusingOn(Ports[Run.Port].Site.Get())) { return; }
	if (bChartOpen || (ClosedAt && ClosedAt==GFrameCounter))
	{
		// Do not let closing with F also reopen the card in this frame.
		if (Rider) { Use=false; }
		return;
	}
	const auto* Pad=Cast<APlayerController>(By.GetController());
	if (!Pad || ASpaceGameMode::IsMenuOpen(&By)) { return; }
	if (!Rider)
	{
		int32 Port=INDEX_NONE;
		if (Pad->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom) && Pick(By,Port)==EFocus::Board) { Use=true; }
		return;
	}
	const double Rate=FMath::Min(Dt,.07)*2.46;
	Yaw+=Rate*Starling::Stick(Pad->GetInputAnalogKeyState(EKeys::Gamepad_RightX));
	Pitch+=Rate*.83*Starling::Stick(Pad->GetInputAnalogKeyState(EKeys::Gamepad_RightY));
	Use|=Pad->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)
		|| (!Run.Locked() && Pad->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right));
}

void FSpaceShuttle::ReadDial(ASpaceCharacter& By)
{
	if (!AtDial(By) || bChartOpen || ClosedAt==GFrameCounter || !By.GetWorld()) { return; }
	auto* Game=By.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || Game->MenuStack.IsOpen()) { return; }
	Game->MenuOpenedFrame=GFrameCounter;
	bChartOpen=true;
	NextChart=Run.Time+.37;
	Game->MenuStack.Open([this,Game](FSpaceMenuPage& Page) { FlightCard(*Game,Page); });
}

void FSpaceShuttle::TrackCard(ASpaceGameMode& Realm,bool ForceClose)
{
	if (!bChartOpen) { return; }
	auto& Menu=Realm.MenuStack;
	const auto Same=[&]()
	{
		return Menu.Depth()==1 && Menu.Page().Title==StarlingCard::Title;
	};
	if (Same())
	{
		if (!Run.Travelling() || !Guest.IsValid() || ForceClose) { Menu.Close(); }
		else if (Run.Time>=NextChart)
		{
			NextChart=Run.Time+.37;
			Menu.Refresh();
		}
		if (Same() && !Realm.bScripted && GFrameCounter!=Realm.MenuOpenedFrame)
		{
			if (const auto* Pad=Cast<APlayerController>(Guest->GetController()))
			{
				if (Pad->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right)) { Menu.Back(); }
				else if (Pad->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Down)) { Menu.Move(1); }
				else if (Pad->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Up)) { Menu.Move(-1); }
				else if (Pad->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)) { Menu.Pick(); }
			}
		}
	}
	if (!Same())
	{
		bChartOpen=false;
		ClosedAt=GFrameCounter;
	}
}

void FSpaceShuttle::ShipTicket(const ASpaceGameMode& Realm,FSpaceMenuDetail& Detail,int32 Port) const
{
	Detail.Kind=TEXT("OPEN RETURN");
	Detail.Glyph=TEXT("ship");
	Detail.Title=TEXT("Your ship stays put");
	Detail.Body=TEXT("The Skylark carries passengers and mail. You can fly back from Gate 3 at either end, free of charge.");
	const auto* Ship=Realm.PlayerShip();
	if (!IsValid(Ship)) { return; }
	Detail.Title=Ship->Class().Name;
	const auto* Pad=Ship->IsLanded() ? Ship->PadInReach() : nullptr;
	const auto* Here=Ports[Port].Site.Get();
	const auto* Other=Ports[1-Port].Site.Get();
	const int32 Dock=Realm.DockedPlace();
	if (Here && Other && Dock>=0)
	{
		if (Here->PlaceIndex()==Dock)
		{
			Detail.Body=Port
				? TEXT("Your ship is at Meridian. Follow the Lantern Room signs to the lift. For a ship on a city pad, take the ferry from Spice Pier.")
				: TEXT("Your ship is at Highport. Leave through Rim Transfer. Take the train to the Galleria for Hangar One.");
		}
		else if (Other->PlaceIndex()==Dock)
		{
			Detail.Body=Port
				? TEXT("Your ship is waiting at Highport. Return here to Gate 3 and take the red seat on a free flight back to Rim Transfer.")
				: TEXT("Your ship is waiting at Meridian. A free flight back from Gate 3 will take you to the Lantern Room on Capital Quay.");
		}
		else
		{
			Detail.Body=TEXT("Your ship is at another port. The Skylark only runs between Highport and Meridian. You can return to your departure gate for free.");
		}
		Detail.Stat(TEXT("Port"),Realm.Sim.PlaceName(Dock));
		if (Pad && Pad->Place==Dock)
		{
			const FString Identifier=Pad->Callsign();
			if (!Identifier.IsEmpty()) { Detail.Stat(TEXT("Pad"),Identifier); }
		}
	}
	else
	{
		Detail.Stat(TEXT("Status"),Ship->IsLanded() ? TEXT("Landed off pad") : TEXT("Away from pad"));
	}
	const auto Distance=FVector::Distance(Ship->GetActorLocation(),Room(Port).GetLocation())*.01;
	Detail.Stat(TEXT("From the hall"),Distance<1000. ? FString::Printf(TEXT("%.0f m"),Distance)
		: FString::Printf(TEXT("%.1f km"),Distance*.001));
	Detail.Stat(TEXT("Return fare"),TEXT("Free"));
}

void FSpaceShuttle::FlightCard(ASpaceGameMode& Realm,FSpaceMenuPage& Page)
{
	if (!InService() || !Run.Travelling()) { return; }
	const bool bUp=Run.Destination()==0;
	const int32 Minutes=Starling::ArrivalMinutes(Run,Realm.Books().Now(),FSpaceEconomy::DaySeconds);
	const FString Arrival=FString::Printf(TEXT("%02d:%02d"),Minutes/60,Minutes%60);
	const FVector At=Vessel().GetLocation();
	const double Above=FVector::Distance(At,Berth(0).GetLocation())*.01;
	const double Below=FVector::Distance(At,Berth(1).GetLocation())*.01;
	const double Progress=Above/FMath::Max(1.,Above+Below);
	const double LeftM=bUp ? Above : Below;
	const int32 Left=FMath::CeilToInt(Run.Seconds());

	Page.Title=StarlingCard::Title;
	Page.Subtitle=bUp ? TEXT("MERIDIAN    TO    HIGHPORT") : TEXT("HIGHPORT    TO    MERIDIAN");
	Page.Status=FString::Printf(TEXT("To arrival    %d:%02d"),Left/60,Left%60);
	Page.Glyph=TEXT("ship");
	Page.Accent=FLinearColor(1.f,.644f,.323f);
	Page.Art=[bUp,Arrival,Progress,LeftM](const FSpacePaint& P,float X,float Y,float W,float H,int32)
	{
		StarlingCard::Route(P,X,Y,W,H,Progress,LeftM,Arrival,bUp);
	};

	auto Close=[&Realm]() { Realm.MenuStack.Close(); };
	auto& Map=Page.Add(TEXT("Flight path"),TEXT("LIVE"),Arrival);
	Map.Meter=FMath::Clamp(Run.Time/Starling::Duration,0.,1.);
	Map.MeterColour=Page.Accent;
	Map.Act=Close;
	Map.Hint=TEXT("Back to the window. The flight continues while you read.");
	auto& Destination=Page.Add(TEXT("Getting off"),FString(),TEXT("03"));
	Destination.Detail.Kind=TEXT("ARRIVALS    /    EXIT BEHIND YOUR SEAT");
	Destination.Detail.Title=bUp ? TEXT("Rim Transfer") : TEXT("Lantern Room");
	Destination.Detail.Body=bUp
		? TEXT("When the chime sounds, stand up and turn around. Walk through the gate to the post office, then turn left for the train. Ride to the Galleria for Hangar One.")
		: TEXT("Stand after the chime. Walk back through the cabin and follow the Lantern Room signs. The lift takes you down to Spice Pier and the ferry into town.");
	Destination.Detail.Stat(TEXT("Doors open"),Arrival);
	Destination.Detail.Stat(TEXT("Return"),TEXT("Same gate"));
	Destination.Detail.Stat(TEXT("Fare"),TEXT("Free"));
	auto& BerthRow=Page.Add(TEXT("Returning to your ship"));
	ShipTicket(Realm,BerthRow.Detail,Run.Destination());

	const auto DestinationIndex=Run.Destination();
	const int32 Marks=Mail.Done() || Mail.Step==Starling::Cover::EStep::Back ? 2 : Mail.Pending() ? 1 : 0;
	auto& LetterRow=Page.Add(TEXT("First flight cover"),FString(),FString::Printf(TEXT("%d / 2"),Marks));
	LetterRow.Detail.Kind=TEXT("POSTAL ARCHIVE    /    FIRST EDITION");
	LetterRow.Detail.Title=Mail.Done() ? TEXT("The first passenger") : TEXT("The cousins’ envelope");
	LetterRow.Detail.Body=Mail.Done()
		? TEXT("Your envelope hangs in the case at both ports. The postmasters exchange another sack of letters every time the Skylark flies.")
		: !Mail.Pending() ? TEXT("There is a request at the post office. Two cousins are looking for a passenger to carry an envelope on this route.")
		: Mail.Destination()!=DestinationIndex ? TEXT("Your postmark is at the other end of this line. Catch the free return and take the envelope to the postmaster.")
		: Marks==1 ? TEXT("You have the first mark. When you arrive, take the envelope to the postmaster. The other cousin will put a second mark next to the first.")
		: TEXT("You have both marks. Bring the envelope back to the waiting cousin. There is a space on the wall beside the arrivals door.");
	LetterRow.Detail.Stat(TEXT("Highport"),Marks==2 || (Marks && Mail.Origin==0) ? TEXT("Blue ring") : TEXT("Pending"));
	LetterRow.Detail.Stat(TEXT("Meridian"),Marks==2 || (Marks && Mail.Origin==1) ? TEXT("Red tower") : TEXT("Pending"));

	Page.Heading(TEXT("From the window"));
	auto& Ring=Page.Add(TEXT("Highport"),FString(),TEXT("ORBIT"));
	Ring.Detail.Kind=TEXT("WINDOW GUIDE    /    01");
	Ring.Detail.Title=TEXT("The blue ring");
	Ring.Detail.Body=TEXT("The ring on the postmark is Highport. Look for the berths that project from its rim. A little train carries passengers between the outer gallery and the central hall.");
	auto& Quay=Page.Add(TEXT("Meridian"),FString(),TEXT("COAST"));
	Quay.Detail.Kind=TEXT("WINDOW GUIDE    /    02");
	Quay.Detail.Title=TEXT("The red tower");
	Quay.Detail.Body=TEXT("The tower on the red stamp is the lantern over Capital Quay. Below the glass room, the long straight edge of Spice Pier follows the ferry channel.");
	Page.Add(TEXT("Return to the window")).Act=Close;
}
