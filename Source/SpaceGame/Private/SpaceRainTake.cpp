#include "SpaceRainTake.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceRainHouse.h"
#include "SpaceRainSpeech.h"
#include "SpaceSite.h"
#include "SpaceTalkRows.h"
#include "UnrealClient.h"

namespace RainTake
{
	static FVector Feet(const ASpaceCharacter& By,FVector Up)
	{
		return By.GetActorLocation()-Up*By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	static FVector At(const ASpaceSite& Site,RainWalk::P House)
	{
		return FSpaceRainHouse::World(Site,{House.X,House.Y,House.Z});
	}
	static FString Label(const RainWalk::Mark& Mark)
	{
		return FString(UTF8_TO_TCHAR(Mark.Name));
	}
}

void FSpaceRainTake::Plan(int32 Outlet)
{
	auto* City=Town.Get();
	Basin=Outlet;
	Expected=0.;
	Route.Reset();
	RainWalk::Route(Id,bCrew,Basin,[&](const RainWalk::Mark& Row)
	{
		const auto Point=RainTake::At(*City,Row.Foot);
		if (!Route.IsEmpty()) { Expected+=FVector::VectorPlaneProject(Point-Route.Last().Floor,Up).Size(); }
		Route.Add({Row,Point,RainTake::At(*City,Row.Face)});
	});
}

bool FSpaceRainTake::Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note)
{
	*this=FSpaceRainTake();
	auto* House=Site.RainHouse();
	if (!House || !IsScenario(Scenario)) { Note=TEXT("Rain House or its collision companions are missing"); return false; }
	if (House->Status().Active())
	{
		Note=TEXT("Expected a fresh water ticket"); return false;
	}
	Id=Scenario;
	Town=&Site;
	Up=Site.GetActorUpVector();
	Initial=Game.Books().Credits();
	Served=House->Status().Served;
	bCrew=!ASpaceNpc::AreNpcsDisabled();
	Plan(House->Quote(Site).Outlet);
	if (Route.IsEmpty()) { return false; }
	Last=Feet=Route[0].Floor;
	Heading=FVector::VectorPlaneProject(Route[0].Look-Feet,Up).GetSafeNormal();
	Site.UpdateCityInteriorStreaming(Feet);
	const TCHAR* const Descriptions[]={
		TEXT("Market, throwing wheel and an order given back to the desk"),
		TEXT("Cross the covered bridge, work the loom and find the paper boat"),
		TEXT("Enter from the low street by the scales, visit the seal room"),
		TEXT("Walk up both flights and find the wind press on the terrace"),
		TEXT("Self service, wrong outlet, short fill, overflow, good seal and release"),
		TEXT("On the roof, a tea stall, a cushion and the view from under the linen"),
		TEXT("Take the long stair down through the store to the lower lane"),
		TEXT("A full water shift from Bell Orders to spice tea on the roof")};
	Note=Descriptions[Id-222];
	return true;
}

void FSpaceRainTake::Photo(const FString& Directory,const FString& Tag,bool bUI)
{
	if (Tag.IsEmpty() || Photos.Contains(Tag) || FScreenshotRequest::IsScreenshotRequested()) { return; }
	IFileManager::Get().MakeDirectory(*Directory,true);
	FScreenshotRequest::RequestScreenshot(Directory / FString::Printf(TEXT("rain_%d_%s.png"),Id,*Tag),bUI,false);
	Photos.Add(Tag);
}

void FSpaceRainTake::Next()
{
	++Leg;
	Choice=0;
	Dwell=Approach=Waiting=0.;
	bUse=bOpened=bClosing=bArrived=false;
	Worker.Reset();
}

void FSpaceRainTake::Speak(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory)
{
	using namespace SpaceRainSpeech;
	using RainWalk::Act;
	using Rain::EPost;
	using Rain::EStep;
	const auto& Mark=Route[Leg].Mark;
	auto& Menu=Game.Menu();
	auto* Host=Worker.Get();
	auto* House=Town->RainHouse();
	const auto& Job=House->Status();
	if (Waiting>23.) { Error=TEXT("no reply from the worker"); return; }
	if (!Menu.IsOpen()) { return; }
	if (!Host || House->Worker(*Host)!=Mark.Staff || Game.Dialogue.Speaker.Get()!=Host
		|| !Host->InDialogue() || Menu.Page().SpokenLine.IsEmpty())
	{
		Error=TEXT("wrong worker, counter or conversation");
		return;
	}
	if (!Game.Dialogue.Greeting.IsEmpty()) { Dwell=0.; return; }
	if (Choice==0)
	{
		if (Dwell<1.442) { return; }
		const TCHAR* Row=TEXT("");
		const TCHAR* ExpectedReply=TEXT("");
		switch (Mark.Task)
		{
		case Act::Issue:
			Row=TEXT("I can draw the next measure.");
			// The clerk honours the printed offer if a shift changes
			// during the greeting. Check against that slip after issue.
			break;
		case Act::Ask:
			if (Mark.Staff==EPost::Weaver) { Row=TEXT("Who drew the boat in your book?"); ExpectedReply=Album; }
			else if (Mark.Staff==EPost::Potter) { Row=TEXT("Why is the seal kept downstairs?"); ExpectedReply=Tally; }
			else { Row=TEXT("How do people find this place?"); ExpectedReply=NextTea; }
			break;
		case Act::Help:
			Row=TEXT("Where do I take this slip?"); ExpectedReply=Job.Selected() ? Draw : Switch;
			break;
		case Act::Return:
			Row=TEXT("Put my slip back on the hook."); ExpectedReply=Leave;
			break;
		case Act::Deliver:
			Row=TEXT("Here's the seal for your water.");
			ExpectedReply=Basin==0 ? ThankDye : Basin==1 ? ThankKiln : ThankGarden;
			break;
		case Act::Tea:
			Row=TEXT("A cup for the water run, please."); ExpectedReply=PaidTea;
			break;
		default: Error=TEXT("missing Rain House conversation"); return;
		}
		if (!Menu.Find(Row)) { Error=FString::Printf(TEXT("missing choice '%s' for %s"),Row,*Host->Name()); return; }
		Menu.Pick();
		if (Mark.Task==Act::Issue)
		{
			ExpectedReply=Job.Ticket.Outlet==0 ? AcceptDye : Job.Ticket.Outlet==1 ? AcceptKiln : AcceptGarden;
		}
		if (!Menu.IsOpen() || Menu.Page().SpokenLine!=ExpectedReply)
		{
			Error=FString::Printf(TEXT("incorrect spoken line from %s"),*Host->Name()); return;
		}
		switch (Mark.Task)
		{
		case Act::Issue:
			if (Job.Step!=EStep::Issued) { Error=TEXT("worker did not reserve the slip"); return; }
			break;
		case Act::Help: if (Job.Step!=EStep::Issued) { Error=TEXT("got directions but lost ticket"); return; } break;
		case Act::Return: bReturned=!Job.Active(); break;
		case Act::Deliver: bDelivered=Job.Step==EStep::Delivered; break;
		case Act::Tea:
			bServed=Walker.ReceivingDrinkFrom(Host) && Menu.Page().bHandingOver;
			bPaid=Job.Served==Served+1 && !Job.Active() && Walker.Drink().Drink==SpaceRefreshment::EDrink::Spice;
			break;
		default: break;
		}
		++Staff;
		Dwell=0.;
		Choice=1;
		return;
	}
	if (Dwell>.812) { Photo(Directory,RainTake::Label(Mark)+TEXT("_reply"),true); }
	if (Menu.Page().bHandingOver)
	{
		if (Dwell>1.866) { Photo(Directory,TEXT("cup"),true); }
		return;
	}
	if (Dwell<3.623) { return; }
	if (Mark.Task==Act::Tea && Menu.Find(TEXT("A cup for the water run, please.")))
	{
		Error=TEXT("second free tea was offered"); return;
	}
	if (!Menu.Find(SpaceTalkRows::Leave)) { Error=TEXT("missing dialogue exit"); return; }
	Menu.Pick();
	if (Menu.IsOpen()) { Error=TEXT("dialogue exit failed"); return; }
	Next();
}

void FSpaceRainTake::Operate(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	using RainWalk::Act;
	using Rain::EStep;
	using Rain::EUse;
	const auto& Mark=Route[Leg].Mark;
	auto* House=Town->RainHouse();
	const auto& Job=House->Status();
	const auto Task=Mark.Task;
	const double T=Town->GetWorld()->GetAudioTimeSeconds();
	Waiting+=Dt;
	Dwell+=Dt;
	if (Mark.Staff!=Rain::EPost::Other) { Speak(Game,Walker,Directory); return; }
	if (Game.Menu().IsOpen()) { Error=TEXT("unexpected dialogue or terminal"); return; }
	ASpaceCharacter::FCommands Input;
	if (Waiting>15.42)
	{
		Error=FString::Printf(TEXT("control stalled on %s, phase %d"),*RainTake::Label(Mark),Choice);
		return;
	}
	if (Task==Act::Seat)
	{
		if (!Walker.IsInSmartObjectSlot())
		{
			if (bSeat && bRise)
			{
				const auto Foot=RainTake::Feet(Walker,Up);
				if (FVector::Dist(Foot,Route[Leg].Floor)>158.) { Error=TEXT("bad exit from cushion"); return; }
				Last=Foot;
				Next();
			}
			return;
		}
		const auto& Seat=Walker.ActiveSmartObjectClaim();
		if (!Seat.IsValid() || Seat.PartId!=TEXT("arch_kharis_low_table_cushions")
			|| !Seat.bHasSeatHip || Walker.HasVisibleBackKit())
		{
			Error=TEXT("cushion was not usable"); return;
		}
		bSeat=true;
		if (Dwell>.52 && Dwell<1.19) { Input.YawRad=-.631*Dt; }
		if (Dwell>2.182) { Photo(Directory,TEXT("sit")); }
		if (Dwell>3.674 && !bRise) { Input.bUse=bRise=true; }
		Walker.Script=Input;
		return;
	}
	if (Task==Act::Sip)
	{
		const auto& Cup=Walker.Drink();
		if (Cup.CanReceive())
		{
			if (Sips!=SpaceRefreshment::FPortion::Servings) { Error=TEXT("lost the tea"); return; }
			Next();
			return;
		}
		if (Cup.Drink!=SpaceRefreshment::EDrink::Spice || !Cup.bOut) { Error=TEXT("wrong drink in hand"); return; }
		if (!Cup.IsSipping() && Clock-LastSip>.72)
		{
			if (Cup.Remaining!=SpaceRefreshment::FPortion::Servings-Sips)
			{
				Error=TEXT("wrong tea serving count"); return;
			}
			Input.bFire=true; // sip from the cup already in the player's hand
			LastSip=Clock;
			++Sips;
		}
		if (Cup.IsSipping() && Cup.Time>1.084f) { Photo(Directory,TEXT("spice")); }
		Walker.Script=Input;
		return;
	}

	// The button is pressed with the reticle on a specific control. Even a
	// consultation with the seal instructions must be observed at the site.
	if (House->UsedAt<=BeforeTime || House->LastUse!=Mark.Item)
	{
		if (Dwell>1.84) { Error=TEXT("use missed the part under the reticle"); }
		return;
	}
	const auto Again=[&]()
	{
		if (House->Target(*Town,Walker)!=Mark.Item || !Walker.IsFocusingOn(Town.Get())) { return false; }
		BeforeTime=House->UsedAt;
		Dwell=0.;
		Input.bUse=true;
		Walker.Script=Input;
		return true;
	};
	if (Dwell<.168) { return; }
	switch (Task)
	{
	case Act::Issue:
		if (Job.Step!=EStep::Issued) { Error=TEXT("no slip from the board"); return; }
		break;
	case Act::Return:
		bReturned=!Job.Active();
		break;
	case Act::Work:
		if ((Mark.Item==EUse::Book && !House->bReadAlbum) || (Mark.Item==EUse::Loom && !House->bReadLoom)
			|| (Mark.Item==EUse::Wheel && !House->bReadPot) || (Mark.Item==EUse::WindPress && !House->bReadGarden))
		{
			Error=TEXT("inactive workshop"); return;
		}
		if (Dwell>1.202) { Photo(Directory,RainTake::Label(Mark)+TEXT("_read"),true); }
		if (Dwell<1.766) { return; }
		++Used;
		break;
	case Act::Select:
		if (Dwell<.557) { return; }
		if (Job.Dial!=(LastDial+1)%3 || !Job.Settled(T)) { Error=TEXT("the brass dial did not settle"); return; }
		if (!Job.Selected())
		{
			if (Turns>=2) { Error=TEXT("painted pointer missed its stop"); return; }
			if (Again()) { ++Turns; LastDial=Job.Dial; }
			return;
		}
		if (Dwell<1.154) { return; }
		Photo(Directory,TEXT("selected"),true);
		++Turns;
		break;
	case Act::Wrong:
		bIncorrect=Job.Step==EStep::Issued && Job.Selected() && Job.Errors==BeforeErrors
			&& int(Mark.Item)-int(EUse::Indigo)!=Job.Ticket.Outlet;
		if (!bIncorrect) { Error=TEXT("wrong tap had an effect"); return; }
		break;
	case Act::Short:
	case Act::Overflow:
	case Act::Measure:
		if (Job.Opening())
		{
			bOpened=true;
			if (Job.Level>.971) { Photo(Directory,RainTake::Label(Mark)+TEXT("_glass"),true); }
			if (!bClosing && ((Task==Act::Short && Job.Level>.557)
				|| (Task==Act::Measure && Job.Level>=Job.Ticket.Measures-.074)))
			{
				bClosing=Again();
			}
			return;
		}
		if (!bOpened) { Error=TEXT("dry tap"); return; }
		if (Task==Act::Measure)
		{
			bMeasured=bClosing && Job.Step==EStep::Measured && Job.Errors==BeforeErrors
				&& FMath::Abs(Job.Level-Job.Ticket.Measures)<=Rain::Window;
			Selected=Job.Level;
			if (!bMeasured) { Error=TEXT("missed target on glass"); return; }
		}
		else
		{
			if (!Job.Settled(T)) { return; }
			if (Job.Step!=EStep::Issued || Job.Errors!=BeforeErrors+1 || Job.Level!=0.
				|| (Task==Act::Short ? (!bClosing || Job.WetLevel>=1.33) : (bClosing || Job.WetLevel<Rain::Capacity-.01)))
			{
				Error=TEXT("unexpected spill or drain result"); return;
			}
			if (Dwell>=1.14) { ++Misses; }
		}
		break;
	case Act::Seal:
		bSealed=Job.Step==EStep::Sealed;
		if (Dwell>.269 && Dwell<.512) { Photo(Directory,TEXT("impression")); }
		break;
	case Act::Deliver:
		bDelivered=Job.Step==EStep::Delivered;
		break;
	case Act::Tea:
		bPaid=Job.Served==Served+1 && !Job.Active() && Walker.Drink().Drink==SpaceRefreshment::EDrink::Spice;
		break;
	default: Error=TEXT("unhandled workshop task"); return;
	}
	if (Dwell<1.14) { return; }
	++Actions;
	Next();
}

void FSpaceRainTake::Survey(ASpaceCharacter& Walker,const FVector& Foot,double Dt)
{
	const auto& Point=Route[Leg];
	const auto From=Leg ? Route[Leg-1].Floor : Point.Floor;
	const FVector Along=FVector::VectorPlaneProject(Point.Floor-From,Up);
	const double Walked=FMath::Clamp((Foot-From).Dot(Along)/FMath::Max(1.,Along.SizeSquared()),.0,1.);
	const double ErrorZ=FMath::Abs((Foot-From-(Point.Floor-From)*Walked).Dot(Up));
	if (ErrorZ>Floor) { Floor=ErrorZ; WorstLeg=Leg; }
	if (ErrorZ>59.) { Error=TEXT("floor lost"); return; }
	const auto Movement=Foot-Last;
	MaxStep=FMath::Max(MaxStep,Movement.Size());
	Travel+=FVector::VectorPlaneProject(Movement,Up).Size();
	const double Elevation=(Foot-Route[0].Floor).Dot(Up);
	Low=FMath::Min(Low,Elevation);
	Peak=FMath::Max(Peak,Elevation);
	const auto HousePos=FSpaceRainHouse::Local(*Town,Foot);
	const auto Flight=RainStair::Flight(HousePos.Y);
	if (RainStair::Passage(HousePos.X,HousePos.Y,HousePos.Z) && Flight.Tread(HousePos.X,HousePos.Y))
	{
		const double R=Walker.GetCapsuleComponent()->GetScaledCapsuleRadius()*.01;
		TreadError=FMath::Max(TreadError,FMath::Abs(HousePos.Z-Flight.Foot(HousePos.X,R))*100.);
		const double Pitch=FMath::RadiansToDegrees(Walker.LookPitchRad());
		PitchHigh=FMath::Max(PitchHigh,Pitch);
		PitchLow=FMath::Min(PitchLow,Pitch);
		bool Stopped=false;
		for (AActor* Resident:Town->Folk())
		{
			if (!IsValid(Resident) || Resident->IsHidden()
				|| FVector::DistSquared(Resident->GetActorLocation(),Foot)>400.*400.) { continue; }
			auto* Local=Cast<ASpaceNpc>(Resident);
			if (Local && Local->IsCalmAndStationary() && Local->StopTimeLeft()>.61
				&& Town->RainHouse()->Passage(*Town,Local->FloorPoint()))
			{
				Stopped=true; break;
			}
		}
		Idle=Stopped ? Idle+Dt : 0.;
		Stalled=FMath::Max(Stalled,Idle);
		++Treads;
	}
	else { Idle=0.; }
	Last=Foot;
}

void FSpaceRainTake::Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	using RainWalk::Act;
	ASpaceCharacter::FCommands Input;
	Walker.Script=Input;
	if (Finished() || !Route.IsValidIndex(Leg)) { return; }
	auto* Site=Town.Get();
	auto* House=Site ? Site->RainHouse() : nullptr;
	if (!House || Site->IsHidden() || Walker.IsDown()) { Error=TEXT("town or visitor unavailable"); return; }
	Clock+=Dt;
	const auto& Job=House->Status();
	// Crossing the shift bell during the opening walk is legitimate. The
	// itinerary branches only after the visitor has the actual slip.
	if (Job.Active() && Job.Ticket.Outlet!=Basin) { Plan(Job.Ticket.Outlet); }
	const auto& Point=Route[Leg];
	const auto& Row=Point.Mark;
	const auto Foot=RainTake::Feet(Walker,Up);
	if (!bUse || Row.Task!=Act::Seat) { Survey(Walker,Foot,Dt); }
	if (!Error.IsEmpty()) { return; }
	if (bUse) { Operate(Game,Walker,Directory,Dt); return; }
	if (Walker.IsInSmartObjectSlot() || Game.Menu().IsOpen()) { Error=TEXT("unexpected seat or menu"); return; }
	if (Id==229 && !Leg && !Walker.Drink().CanReceive())
	{
		// When sharing a test session with the bar-service walk, finish
		// the remaining cup normally before asking anyone for a second.
		if (Clock>16.) { Error=TEXT("earlier order still in hand"); return; }
		if (!Walker.Drink().IsSipping() && Clock-LastSip>.608)
		{
			if (Walker.Drink().bOut) { Input.bFire=true; } else { Input.bToggleDrink=true; }
			LastSip=Clock;
		}
		Walker.Script=Input;
		return;
	}
	Approach+=Dt;
	const FVector Previous=Leg ? Route[Leg-1].Floor : Point.Floor;
	const FVector Flat=FVector::VectorPlaneProject(Point.Floor-Previous,Up);
	const FVector Delta=FVector::VectorPlaneProject(Point.Floor-Foot,Up);
	const double Gap=Delta.Size();
	if (Approach>7.65+Row.Wait+Flat.Size()/94.)
	{
		const auto At=FSpaceRainHouse::Local(*Town,Foot);
		Error=FString::Printf(TEXT("blocked %d/%s short=%.0fcm at=(%.2f,%.2f,%.2f) aim=%d need=%d host=%d"),
			Leg,*RainTake::Label(Row),Gap,At.X,At.Y,At.Z,int(House->Target(*Town,Walker)),int(Row.Item),int(Row.Staff));
		return;
	}
	const auto Eye=Walker.InteractionHeadCm();
	const auto View=Walker.LookDirection().GetSafeNormal();
	const auto Ahead=FVector::VectorPlaneProject(View,Up).GetSafeNormal();
	const auto Right=Up.Cross(Ahead);
	const bool Pause=Row.Wait>0.;
	const bool bWorker=Row.Staff!=Rain::EPost::Other;
	bArrived|=Gap<(Pause ? 5.9 : 9.4);
	FVector Aim=View;
	if (!bArrived)
	{
		const auto D=Delta.GetSafeNormal();
		const double Speed=FMath::Clamp(Gap/(Pause ? 53. : 36.),.221,1.);
		Input.bWalk=true;
		Input.Forward=D.Dot(Ahead)*Speed;
		Input.Right=D.Dot(Right)*Speed;
		const double Grade=Up.Dot(Point.Floor-Previous)/FMath::Max(1.,Flat.Size());
		Aim=(D+Up*(Grade*.593-.082)).GetSafeNormal();
	}
	if (Pause && (bArrived || Gap<118.))
	{
		if (bWorker && !Worker.IsValid()) { Worker=House->Attendant(*Town,Row.Staff); }
		const auto Target=Worker.IsValid() ? Worker->TalkPoint() : Point.Look;
		Aim=(Target-Eye).GetSafeNormal();
	}
	const double Limit=2.798*Dt;
	const auto Pitch=[&](const FVector& V){return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.));};
	Input.YawRad=FMath::Clamp(FMath::Atan2(Aim.Dot(Right),Aim.Dot(Ahead)),-Limit,Limit);
	Input.PitchRad=FMath::Clamp(Pitch(Aim)-Pitch(View),-Limit,Limit);
	if (bArrived && !Pause) { Next(); }
	else if (bArrived && View.Dot(Aim)>.996)
	{
		Dwell+=Dt;
		if (Dwell>Row.Wait*.683) { Photo(Directory,RainTake::Label(Row)); }
		if (Dwell>Row.Wait)
		{
			if (Row.Task==Act::Look) { Next(); }
			else if (Row.Task==Act::Sip) { bUse=true; Dwell=0.; }
			else
			{
				const bool Aimed=Row.Task==Act::Seat ? Walker.FocusPrompt()==TEXT("Sit on Floor Cushion")
					: bWorker ? Worker.IsValid() && Worker->HasAppearance() && Walker.IsFocusingOn(Worker.Get())
					: Walker.IsFocusingOn(Site) && House->Target(*Site,Walker)==Row.Item;
				if (Aimed)
				{
					LastDial=Job.Dial;
					BeforeErrors=Job.Errors;
					BeforeTime=House->UsedAt;
					Dwell=0.;
					Input.bUse=bUse=true;
				}
			}
		}
	}
	Walker.Script=Input;
}

bool FSpaceRainTake::Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const
{
	using RainWalk::Act;
	Walker.Script=ASpaceCharacter::FCommands();
	auto* House=Town.IsValid() ? Town->RainHouse() : nullptr;
	if (!House || Route.IsEmpty()) { return false; }
	const FVector End=RainTake::Feet(Walker,Up)-Route.Last().Floor;
	const double Gap=FVector::VectorPlaneProject(End,Up).Size();
	const double Z=End.Dot(Up);
	const double Look=Walker.LookDirection().Dot((Route.Last().Look-Walker.InteractionHeadCm()).GetSafeNormal());
	const auto& Job=House->Status();
	const auto Balance=static_cast<int64>(Game.Books().Credits())-Initial;
	int32 Talks=0,Parts=0;
	for (const auto& Point:Route)
	{
		Talks+=int32(Point.Mark.Staff!=Rain::EPost::Other);
		Parts+=int32(Point.Mark.Item!=Rain::EUse::None);
	}
	const bool bWalked=Error.IsEmpty() && Leg==Route.Num() && Z>-17. && Z<17. && Gap<24. && Look>.969
		&& !Walker.GetCharacterMovement()->IsFalling() && !Walker.IsInSmartObjectSlot() && !Walker.IsDown()
		&& !Game.Menu().IsOpen() && Travel>Expected*.891 && Travel<Expected*1.261 && Floor<34. && MaxStep<115.;
	const bool bClimb=Id==225 || Id==226 || Id==228 || Id==229;
	const bool bStairs=!bClimb || (Treads>31 && TreadError<24.5 && Stalled<2.75
		&& (Id==228 || PitchHigh>7.) && (Id==225 || PitchLow<-9.)
		&& Peak-Low>(Id==226 ? 315. : 666.));
	const bool bShift=Id==226 || Id==229;
	const bool bProcess=!bShift || (Turns>0 && Turns<=3 && bMeasured && bSealed && Misses==Job.Errors
		&& Job.Ticket.Outlet==Basin && FMath::Abs(Selected-Job.Ticket.Measures)<=Rain::Window);
	const bool bOkay=bWalked && bStairs && bProcess && !Job.Active() && Staff==Talks && Actions==Parts
		&& !Balance && Job.Served==Served+int32(Id==229) && (Id!=222 || (bReturned && Used==1))
		&& (Id!=223 || (Used==2 && House->bReadAlbum && House->bReadLoom))
		&& (Id!=224 || Used==2) && (Id!=225 || (Used==1 && House->bReadGarden))
		&& (Id!=226 || (bIncorrect && Misses==2 && bReturned))
		&& (Id!=227 || (bSeat && bRise && Used==1))
		&& (Id!=229 || (bDelivered && bPaid && bServed==bCrew && Sips==SpaceRefreshment::FPortion::Servings
			&& Walker.Drink().CanReceive() && Job.NextAt>Town->GetWorld()->GetAudioTimeSeconds()));
	const TCHAR* const Skill[]={TEXT("bell"),TEXT("dyeloft"),TEXT("glaze"),TEXT("climb"),
		TEXT("retry"),TEXT("lounge"),TEXT("descent"),TEXT("tea_shift")};
	Note+=FString::Printf(TEXT(", %s=%d walked=%d/%d %.1fm gap=%.1f z=%+.1f look=%.3f max_floor=%.1f@%d step=%.1f staff=%d/%d parts=%d/%d reads=%d seat=%d/%d net=%lld secs=%.1f prompt=%s %s"),
		Skill[Id-222],bOkay,Leg,Route.Num(),Travel*.01,Gap,Z,Look,Floor,WorstLeg,MaxStep,Staff,Talks,Actions,Parts,Used,
		bSeat,bRise,static_cast<long long>(Balance),Clock,*Walker.FocusPrompt(),*Error);
	if (bClimb)
	{
		Note+=FString::Printf(TEXT(", height=%.2fm treads=%d peak_err=%.1f pitch=%.1f..%.1f idle=%.2fs"),
			(Peak-Low)*.01,Treads,TreadError,PitchLow,PitchHigh,Stalled);
	}
	if (bShift)
	{
		Note+=FString::Printf(TEXT(", assignment=%d goal=%d dial=%d turns=%d reject=%d misses=%d drawn=%.3f seal=%d back=%d deliver=%d reward=%d handoff=%d sips=%d"),
			Basin,Job.Ticket.Measures,Job.Dial,Turns,bIncorrect,Misses,Selected,bSealed,bReturned,bDelivered,bPaid,bServed,Sips);
	}
	if (!bOkay)
	{
		if (Game.Menu().IsOpen()) { Game.Menu().Close(); }
		// Don't let a failed practice walk lock the next scenario's well.
		if (Job.Active() && (bShift || Id==222)) { House->Cancel(); }
	}
	return bOkay;
}
