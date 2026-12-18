#include "SpaceArcadeTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceArcades.h"
#include "SpaceArcadeSpeech.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceMenu.h"
#include "SpaceTalkRows.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceStairTreads.h"
#include "SpaceTernHouse.h"
#include "UnrealClient.h"

namespace ArcadeTake
{
	static FVector Feet(const ASpaceCharacter& Walker,FVector Up)
	{
		return Walker.GetActorLocation()-Up*Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

void FSpaceArcadeTake::Photo(const FString& Directory,const FString& Tag,bool bUI)
{
	if (Tag.IsEmpty() || Photos.Contains(Tag) || FScreenshotRequest::IsScreenshotRequested()) { return; }
	IFileManager::Get().MakeDirectory(*Directory,true);
	FScreenshotRequest::RequestScreenshot(Directory / FString::Printf(TEXT("arcade_%d_%s.png"),Id,*Tag),bUI,false);
	Photos.Add(Tag);
}

void FSpaceArcadeTake::Next()
{
	++Leg;
	Dwell=Approach=Waiting=.0;
	Phase=0;
	bArrived=bUse=false;
	Attendant.Reset();
}

void FSpaceArcadeTake::Survey(ASpaceCharacter& Walker,const FVector& Foot,double Dt)
{
	const auto& Mark=Route[Leg];
	const auto From=Leg && !ArcadeWalk::Discontinuity(Route[Leg-1].Act) ? Route[Leg-1].Floor : Mark.Floor;
	const FVector Along=FVector::VectorPlaneProject(Mark.Floor-From,Up);
	const double Progress=FMath::Clamp((Foot-From).Dot(Along)/FMath::Max(1.,Along.SizeSquared()),.0,1.);
	double Z=FMath::Abs((Foot-From-(Mark.Floor-From)*Progress).Dot(Up));
	Ramp=FMath::Max(Ramp,Z);
	const auto* Hall=Town->Arcades();
	using Part=FSpaceArcades::EPart;
	if (!bClock)
	{
		bClock=Hall->Loaded(Part::Hour,FSpaceArcadeCard::Uptown) && Hall->Loaded(Part::Minute,FSpaceArcadeCard::Uptown);
	}
	if (Id>=259)
	{
		const auto P=Hall->Find(Plot)->FromSite(FSpaceArcades::SiteM(*Town,Foot));
		const bool Lower=FMath::Abs(FMath::Abs(P.X)-1.35)<.81 && P.Z<4.92 && P.Y>=-4.645 && P.Y<=2.04;
		const bool Upper=FMath::Abs(P.Y-6.636)<1.07 && P.Z>3.81 && P.X>=-3.801 && P.X<=3.534;
		if (Lower || Upper)
		{
			const double Radius=Walker.GetCapsuleComponent()->GetScaledCapsuleRadius()*.01;
			const double Floor=Lower ? SpaceStairTreads::ArcadeLower.Support(P.Y,Radius)
				: SpaceStairTreads::ArcadeUpper.Support(P.X,Radius);
			// On the return descent the foot can be on the first two
			// nosings while its centre is already beyond the last riser.
			// Compare with the actual support, keeping the linear projection
			// for diagnosis. The separate tread error limit is stricter.
			Z=FMath::Abs(P.Z-Floor)*100.;
			Tread=FMath::Max(Tread,Z);
			++FloorSamples;
		}
	}
	const double Above=(Foot-Route[0].Floor).Dot(Up);
	Low=FMath::Min(Low,Above);
	High=FMath::Max(High,Above);
	if (Z>Height) { Height=Z; WorstLeg=Leg; }
	if (Z>58.) { Error=TEXT("walkable floor lost"); return; }
	const auto Move=Foot-Last;
	Jump=FMath::Max(Jump,Move.Size());
	Travel+=FVector::VectorPlaneProject(Move,Up).Size();
	Last=Foot;
}

bool FSpaceArcadeTake::Looking(ASpaceGameMode& Game,ASpaceCharacter& Walker) const
{
	using Arcade::EUse;
	const auto& Mark=Route[Leg];
	const auto* Site=Town.Get();
	if (Mark.Act==EAct::Seat) { return Walker.FocusPrompt()==TEXT("Sit in Lounge"); }
	if (Mark.Talks() && bCrew)
	{
		return Attendant.IsValid() && Attendant->HasAppearance() && Walker.IsFocusingOn(Attendant.Get());
	}
	if (!Walker.IsFocusingOn(Site)) { return false; }
	if (Mark.Act==EAct::Ledger || Mark.Act==EAct::Deliver || Mark.Act==EAct::Claim)
	{
		const auto Bell=Site->TernHouse()->Target(*Site,Walker);
		return Bell.Address==Desk && Bell.Task==FSpaceTernHouse::ETask::Desk;
	}
	if (Mark.Act==EAct::Transfer)
	{
		const TCHAR* Name=Id==259 ? TEXT("Arcade Express to Uptown East") : Id==267 ? TEXT("Express to Crown Quay") : TEXT("Ferry to Crown Quay");
		return Walker.FocusPrompt().Contains(Name);
	}
	const auto Use=Site->Arcades()->Target(*Site,Walker);
	if (Mark.Act==EAct::Proof) { return Use==EUse::Press; }
	if (Mark.Act==EAct::Locker) { return Use==EUse::Luggage; }
	if (Mark.Act==EAct::Parcel) { return Use==EUse::Parcel; }
	if (Mark.Act==EAct::Model) { return Use==EUse::Dispatch; }
	return Mark.Act==EAct::Trainer && (Use==EUse::Start || Use==EUse::Slip);
}

void FSpaceArcadeTake::Car(ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	const auto* Site=Town.Get();
	const auto& Point=Route[Leg];
	const auto& Lift=Site->Elevators()[LiftIndex];
	const int32 Stop=Lift.CurrentStopIdx;
	const auto& Prompt=Walker.FocusPrompt();
	const auto Foot=ArcadeTake::Feet(Walker,Up);
	const FVector Local=Site->GetActorTransform().InverseTransformPositionNoScale(Foot);
	ASpaceCharacter::FCommands Input;
	Waiting+=Dt;
	if (Waiting>29.) { Error=FString::Printf(TEXT("lift stopped at %d, %s"),Stop,*Prompt); return; }
	const bool Open=!Lift.bMoving && Lift.Stops.IsValidIndex(Stop) && Lift.CabDoorOpenAlpha>.99f
		&& Lift.Stops[Stop].OuterDoorOpenAlpha>.99f && !Lift.bCabDoorsBlocking && !Lift.Stops[Stop].bOuterDoorsBlocking;
	if (Point.Act==EAct::Call)
	{
		if (Open && Stop==2) { Next(); return; }
		if (!bCall && !Lift.bMoving && Stop!=2 && (Prompt.StartsWith(TEXT("CALL ELEVATOR ->"))
			|| Prompt==FString::Printf(TEXT("Call lift to %s"),*Lift.Stops[2].Label)))
		{
			Input.bUse=bCall=true;
		}
		Walker.Script=Input;
		return;
	}
	if (!Site->IsInsideElevator(Walker.GetActorLocation())) { Error=TEXT("fell from lift"); return; }
	Slip=FMath::Max(Slip,FMath::Abs(Local.Z-Lift.CurrentZLocalCm));
	if (bRide)
	{
		Rise=FMath::Max(Rise,FMath::Abs(Lift.CurrentZLocalCm-Lift.Stops[2].ZLocalM*100.));
		Drift=FMath::Max(Drift,FVector::Dist2D(CarFloor,Local));
	}
	if (Lift.bMoving)
	{
		bMoved=true;
		if (Lift.Phase==ASpaceSite::EElevatorPhase::Moving)
		{
			if (!Lift.bCabDoorsBlocking || Lift.CabDoorOpenAlpha>.001) { Error=TEXT("open cab underway"); return; }
			for (const auto& Entry:Lift.Stops)
			{
				if (!Entry.bOuterDoorsBlocking || Entry.OuterDoorOpenAlpha>.001) { Error=TEXT("unsealed shaft"); return; }
			}
			if (Lift.TravelElapsedSec>1.426) { Photo(Directory,TEXT("descent")); }
		}
	}
	else if (Open && Stop==2 && !bRide && Prompt.StartsWith(TEXT("ELEVATOR ->")))
	{
		CarFloor=Local;
		Input.bUse=bRide=true;
	}
	else if (Open && Stop==0 && bMoved)
	{
		Last=Foot;
		Next();
	}
	Walker.Script=Input;
}

void FSpaceArcadeTake::Speak(ASpaceGameMode& Game,const FString& Directory)
{
	using EStep=FSpaceArcadeCard::EStep;
	const auto& Mark=Route[Leg];
	const auto* Hall=Town->Arcades();
	const auto& Card=Game.ArcadeCard();
	const auto& Order=Hall->Order;
	auto& Menu=Game.Menu();
	const bool DeskVisit=Mark.Act==EAct::Ledger || Mark.Act==EAct::Deliver;
	const bool Talking=bCrew && Mark.Talks();
	const auto* Host=Attendant.Get();
	if (Waiting>29.) { Error=TEXT("no answer at the counter"); return; }
	if (!Menu.IsOpen()) { return; }
	if (Talking)
	{
		if (!Host || Game.Dialogue.Speaker.Get()!=Host || !Host->InDialogue() || Menu.Page().SpokenLine.IsEmpty())
		{
			Error=TEXT("wrong worker or silent greeting"); return;
		}
		if (!Game.Dialogue.Greeting.IsEmpty()) { Dwell=.0; return; }
	}
	if (Dwell>.793) { Photo(Directory,Mark.Tag+FString::Printf(TEXT("_dialogue%d"),Phase),true); }
	if (Dwell<(Phase==0 ? 1.633 : 2.822)) { return; }
	auto Select=[&](const TCHAR* Label,const TCHAR* Expect=nullptr)
	{
		if (!Menu.Find(Label))
		{
			Error=FString::Printf(TEXT("choice '%s' absent at %s"),Label,*Mark.Tag);
			return false;
		}
		Menu.Pick();
		if (Expect && (!Menu.IsOpen() || Menu.Page().SpokenLine!=Expect))
		{
			Error=FString::Printf(TEXT("incorrect reply at %s phase %d"),*Mark.Tag,Phase);
			return false;
		}
		Dwell=.0;
		++Phase;
		return true;
	};
	if (DeskVisit)
	{
		if (Town->TernHouse()->AtDesk(*Town,*Game.PlayerCharacter())!=Desk)
		{
			Error=TEXT("wrong hotel desk"); return;
		}
		if (Talking && !Phase)
		{
			const auto& Key=Game.Guest();
			const bool Done=Key.Host()==Desk && Key.Plate()==FSpaceGuestStay::EPlate::Developed;
			if (Select(Done ? TEXT("I have the restored print.") : Key.Host() ?
				TEXT("About my room.") : TEXT("Do you have a room?"))) { ++Parties; }
			return;
		}
		bRoom=true;
		if (Mark.Act==EAct::Deliver)
		{
			const TCHAR* Stamp=TEXT("Here's your time slip from Tempo.");
			if (!bDelivered)
			{
				if (Card.Step()!=EStep::Signed) { Error=TEXT("no signed time check at reception"); return; }
				if (!Select(Stamp,Talking ? SpaceArcadeSpeech::Receipt : nullptr)) { return; }
				bDelivered=Card.IsMember() && Card.Discount(true)==15 && Card.Discount(false)==15;
				if (!bDelivered) { Error=TEXT("missing stamp"); }
				return;
			}
			if (Menu.Find(Stamp)) { Error=TEXT("a second stamp was offered"); return; }
		}
		if (!Select(TEXT("Leave reception"))) { return; }
	}
	else if (Mark.Act==EAct::Mail)
	{
		if (!Host || !Hall->FreightClerk(*Host)) { Error=TEXT("dispatch clerk moved away"); return; }
		if (!Phase)
		{
			const auto* Request=bMember ? TEXT("What if I check out first?") : TEXT("How do I send a bag?");
			if (!Select(Request,bMember ? SpaceArcadeSpeech::Bag : SpaceArcadeSpeech::Ticket)) { return; }
			++Parties;
			return;
		}
		if (Phase==1)
		{
			bClerk=Select(TEXT("Where do I collect it?"),SpaceArcadeSpeech::Bell);
			return;
		}
		if (!Select(SpaceTalkRows::Leave)) { return; }
	}
	else if (Phase==0)
	{
		const auto Job=Hall->Clerk(*Host);
		if (!Job.Valid() || Job.Plot!=Plot || Job.Side!=Mark.Side)
		{
			Error=TEXT("clerk moved away"); return;
		}
		const auto Quote=Hall->Quote(Game,Job);
		if (!Quote.Valid()) { Error=TEXT("missing inventory item"); return; }
		const TCHAR* Buy=TEXT("Wrap one for me.");
		const auto& Goods=SpaceItems::Type(Quote.Type);
		const int32 Retail=(Goods.Price*11+9)/10;
		if (Mark.Act!=EAct::Cancel && (!Menu.Find(Buy)
			|| Menu.Page().Rows[Menu.Cursor()].Right!=FString::Printf(TEXT("%d cr"),Quote.Price)
			|| Quote.Price!=Card.Price(Retail,Game.Guest().Host()!=0)))
		{
			Error=TEXT("incorrect price or unavailable product"); return;
		}
		++ShopChecks;
		switch (Mark.Act)
		{
		case EAct::Reserve:
			Offer=Quote;
			Before=Game.Pack().Count(Offer.Type);
			if (!Select(Buy,SpaceArcadeSpeech::Hold)) { return; }
			bHold=Order.Current(Card) && Order.Ticket().Matches(Offer)
				&& Game.Pack().Count(Offer.Type)==Before && Initial-Paid==Game.Books().Credits();
			if (!bHold) { Error=TEXT("parcel was not reserved at the quoted price"); return; }
			break;
		case EAct::Cancel:
			if (!Order.At(Plot,Mark.Side) || !Select(TEXT("Put my parcel back, please."),SpaceArcadeSpeech::Return)) { return; }
			if (Order.Pending() || Game.Pack().Count(Offer.Type)!=Before) { Error=TEXT("return failed"); return; }
			++Cancellations;
			break;
		case EAct::Accept:
			if (!Select(TEXT("I'll do the time check."),SpaceArcadeSpeech::Gauge)) { return; }
			if (Card.Step()!=EStep::Issued) { Error=TEXT("missing clock slip"); return; }
			break;
		case EAct::Stamp:
			if (!Select(TEXT("Does the Tern stamp still count?"),SpaceArcadeSpeech::Offer)) { return; }
			bStamped=Quote.Price==(Retail*85+99)/100;
			break;
		case EAct::ReturnVisit:
			bAgain=Card.Bought(Job.Shop) && Quote.Matches(Offer) && Menu.Page().SpokenLine==Hall->Greeting(*Host);
			if (!bAgain) { Error=TEXT("no memory of the purchase"); return; }
			[[fallthrough]];
		case EAct::Directions:
			if (Id==262)
			{
				if (Order.Pending() || Game.Pack().Count(Offer.Type)!=Before) { Error=TEXT("uncollected order followed customer"); return; }
				++Cancellations;
			}
			if (Plot==FSpaceArcadeCard::Uptown && Job.Shop==Arcade::Tempo)
			{
				if (Card.IsMember())
				{
					if (!Select(TEXT("Does the Tern stamp still count?"),SpaceArcadeSpeech::Offer)) { return; }
				}
				else { ++Phase; Dwell=.0; }
			}
			else if (Plot!=FSpaceArcadeCard::Uptown && !Card.IsMember())
			{
				if (!Select(TEXT("Is anyone hiring a runner?"),SpaceArcadeSpeech::Locate)) { return; }
			}
			else if (!Select(TEXT("What's upstairs?"),SpaceArcadeSpeech::Practice)) { return; }
			break;
		default: Error=TEXT("unexpected conversation"); return;
		}
		++Parties;
		return;
	}
	else if (!Select(SpaceTalkRows::Leave)) { return; }
	if (Menu.IsOpen()) { Error=TEXT("could not leave counter"); return; }
	Next();
}

void FSpaceArcadeTake::Luggage(ASpaceGameMode& Game,const FString& Directory)
{
	if (Waiting>16.) { Error=TEXT("luggage transfer timed out"); return; }
	auto& Menu=Game.Menu();
	const bool Shipping=Route[Leg].Act==EAct::Locker;
	const auto* Bag=Game.LeftLuggage(Desk);
	const auto& Card=Game.ArcadeCard();
	const auto* By=Game.PlayerCharacter();
	if (!IsValid(By) || Desk!=FSpaceArcadeCard::Hotel || Card.IsMember()!=bMember || Stay!=Game.Guest().Revision()
		|| (Shipping ? !Town->Arcades()->AtLocker(*Town,*By) : Town->TernHouse()->AtDesk(*Town,*By)!=Desk))
	{
		Error=TEXT("lost luggage custody"); return;
	}
	if (Dwell<1.03) { return; }
	if (!bMember)
	{
		// Run in isolation. A new visitor cannot use the stamp-only
		// deposit service. Existing room luggage remains collectible.
		const bool HasBag=Bag && !Bag->IsEmpty();
		if (!Shipping || HasBag!=Menu.IsOpen()) { Error=TEXT("incorrect unstamped access"); return; }
		if (Menu.IsOpen())
		{
			for (const auto& Row:Menu.Page().Rows)
			{
				if (Row.Column==0 && Row.Act && Row.Left!=TEXT("Done"))
				{
					Error=TEXT("unearned deposit"); return;
				}
			}
			if (!Menu.Find(TEXT("Done"))) { Error=TEXT("no exit at baggage office"); return; }
			Menu.Pick();
		}
		bBagService=!Menu.IsOpen();
		Next();
		return;
	}
	if (!Menu.IsOpen()) { Error=TEXT("office or guest desk unavailable"); return; }
	if (!Shipping && !Phase)
	{
		if (!Menu.Find(TEXT("Collect my luggage."))) { Error=TEXT("dispatch missing at reception"); return; }
		Photo(Directory,TEXT("claim_desk"),true);
		Menu.Pick();
		++Phase;
		Dwell=.0;
		return;
	}
	if (!Bag || !Menu.Page().bTwoPane) { Error=TEXT("no luggage transfer menu"); return; }
	if (BagMoves==(Shipping ? 0 : 1))
	{
		if (!Menu.Find(TEXT("Spare parts"))) { Error=TEXT("test package unavailable"); return; }
		if (!Shipping)
		{
			for (const auto& Row:Menu.Page().Rows)
			{
				if (Row.Column==0 && Row.Act && Row.Left.StartsWith(TEXT("Spare parts")))
				{
					Error=TEXT("desk accepted a new deposit"); return;
				}
			}
			if (!Menu.Page().Rows[Menu.Cursor()].Column) { Menu.Right(); }
		}
		const int32 Limit=Menu.Page().Rows.Num();
		for (int32 N=0;N<Limit;++N)
		{
			const auto& Row=Menu.Page().Rows[Menu.Cursor()];
			if (Row.Column==(Shipping ? 0 : 1) && Row.Left.StartsWith(TEXT("Spare parts")) && Row.Act)
			{
				Menu.Pick();
				++BagMoves;
				Dwell=.0;
				return;
			}
			Menu.Move(1);
		}
		Error=TEXT("transfer would use wrong pane");
		return;
	}
	const int32 Held=Shipping ? 1 : 0;
	if (BagMoves!=2-Held || Game.Pack().Count(TEXT("spares"))!=PackBefore-Held || Bag->Count(TEXT("spares"))!=BagBefore+Held
		|| Game.Books().Credits()!=Initial)
	{
		Error=TEXT("missing or duplicated bag or changed credits"); return;
	}
	Photo(Directory,Shipping ? TEXT("sent") : TEXT("received"),true);
	if (Dwell<1.751 || !Menu.Find(TEXT("Done"))) { return; }
	Menu.Pick();
	if (Menu.IsOpen()) { Error=TEXT("luggage would not close"); return; }
	if (!Shipping) { bBagService=true; }
	Next();
}

void FSpaceArcadeTake::Operate(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	using EPart=FSpaceArcades::EPart;
	using EStep=FSpaceArcadeCard::EStep;
	using Arcade::EUse;
	const auto& Mark=Route[Leg];
	if (Mark.Act==EAct::Call || Mark.Act==EAct::Lift) { Car(Walker,Directory,Dt); return; }
	Dwell+=Dt;
	Waiting+=Dt;
	if (Mark.Act==EAct::Proof) { Impression(Game,Directory); return; }
	if (Mark.Act==EAct::Locker || Mark.Act==EAct::Claim) { Luggage(Game,Directory); return; }
	if (Mark.Talks() || Mark.Act==EAct::Ledger) { Speak(Game,Directory); return; }
	if (Game.Menu().IsOpen()) { Error=TEXT("unexpected menu"); return; }
	if (Waiting>19.32)
	{
		Error=FString::Printf(TEXT("%s control failed phase %d"),*Mark.Tag,Phase); return;
	}
	ASpaceCharacter::FCommands Input;
	if (Mark.Act==EAct::Transfer)
	{
		bSent=true;
		const FVector Foot=ArcadeTake::Feet(Walker,Up);
		const auto D=Foot-Landing;
		if (FVector::VectorPlaneProject(D,Up).Size()<137. && FMath::Abs(D.Dot(Up))<18.)
		{
			bLanded=true;
			Last=Foot;
			Next();
		}
		else if (Waiting>3.21) { Error=TEXT("transfer missed its landing"); }
		return;
	}
	if (Mark.Act==EAct::Seat)
	{
		if (!Walker.IsInSmartObjectSlot())
		{
			if (bSeat && bLeft)
			{
				Last=ArcadeTake::Feet(Walker,Up);
				if (FVector::Dist(Last,Mark.Floor)>94.) { Error=TEXT("bad seat exit"); return; }
				Next();
			}
			return;
		}
		const auto& Slot=Walker.ActiveSmartObjectClaim();
		if (!Slot.IsValid() || Slot.PartId!=TEXT("mkhs_designer_accent_armchair_1m") || !Slot.bHasSeatHip || Walker.HasVisibleBackKit())
		{
			Error=TEXT("wrong seat or obstructed eye"); return;
		}
		bSeat=true;
		if (Dwell>.49 && Dwell<1.341) { Input.YawRad=-.573*Dt; }
		if (Dwell>2.363) { Photo(Directory,TEXT("seated")); }
		if (Dwell>3.675 && !bLeft) { Input.bUse=bLeft=true; }
		Walker.Script=Input;
		return;
	}
	const auto* Hall=Town->Arcades();
	const auto& Card=Game.ArcadeCard();
	const auto& Device=Hall->Machine;
	const double Now=Town->GetWorld()->GetAudioTimeSeconds();
	const auto Use=Hall->Target(*Town,Walker);
	auto Piece=[&](EPart Kind,int32 Side=0)->const UStaticMeshComponent*
	{
		for (const auto& Entry:Hall->Displays)
		{
			if (Entry.Plot==Plot && Entry.Kind==Kind && Entry.Side==Side && Entry.Mesh.IsValid()) { return Entry.Mesh.Get(); }
		}
		return nullptr;
	};
	auto Press=[&](EUse Need)
	{
		if (Use!=Need || !Walker.IsFocusingOn(Town.Get())) { return false; }
		Input.bUse=true;
		Walker.Script=Input;
		Dwell=.0;
		++Phase;
		return true;
	};
	if (Dwell<.149) { return; }
	if (Mark.Act==EAct::Parcel)
	{
		const auto* Box=Piece(EPart::Parcel,Mark.Side);
		if (Hall->Order.Pending() || !Box || Box->IsVisible() || Use==EUse::Parcel
			|| Initial-Game.Books().Credits()!=Paid+Offer.Price || Game.Pack().Count(Offer.Type)!=Before+1
			|| !Card.Bought(Offer.Shop))
		{
			Error=TEXT("checkout amount, pack or tray mismatch"); return;
		}
		if (Dwell>1.024) { Photo(Directory,TEXT("receipt"),true); }
		if (Dwell>1.482) { ++Parcels; Paid+=Offer.Price; Next(); }
		return;
	}
	if (Mark.Act==EAct::Trainer)
	{
		// The unattended branch writes a new slip on the first press.
		if (Phase==0 && Id==266 && !bCrew && !Device.Running())
		{
			if (Card.Step()!=EStep::Issued || !Press(EUse::Start)) { Error=TEXT("self-service clock slip failed"); }
			return;
		}
		if (Device.Running())
		{
			const auto* Pointer=Piece(EPart::Pointer);
			if (!Device.At(Card,Plot) || !Pointer || !Pointer->IsVisible()) { Error=TEXT("missing needle"); return; }
			const double Angle=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Pointer->GetUpVector().Dot(Up),-1.,1.)));
			Hand=FMath::Max(Hand,Angle);
			++Needles;
			if (Missed==.0 && Now-Device.Started>.474 && !Device.InBand(Now) && Press(EUse::Stop))
			{
				Missed=Now;
			}
			else if (Missed>.0 && !bEarly && Now-Missed>.174)
			{
				bEarly=Id!=266 || Card.Step()==EStep::Issued;
				if (!bEarly) { Error=TEXT("an early stop counted"); }
			}
			else if (bEarly && Device.InBand(Now) && FMath::Abs(Device.Needle(Now))<6.)
			{
				Photo(Directory,TEXT("blue"),true);
				Press(EUse::Stop);
			}
			return;
		}
		if (!bEarly || Hand<39. || Needles<7 || (Id==266 && Card.Step()!=EStep::Calibrated))
		{
			Error=TEXT("unverified regulator or retry"); return;
		}
		if (Dwell>1.24) { ++Readings; Next(); }
		return;
	}
	if (Mark.Act!=EAct::Model) { Error=TEXT("unknown device"); return; }
	const auto* Carriage=Piece(EPart::Car);
	if (!Carriage || !Carriage->IsVisible()) { Error=TEXT("missing model carriage"); return; }
	const auto CarPos=Hall->Find(Plot)->FromSite(FSpaceArcades::SiteM(*Town,Carriage->GetComponentLocation()));
	const double Run=9.541+Arcade::FMechanism::Span-CarPos.X;
	if (FMath::Abs(CarPos.Y-6.309)>.02 || FMath::Abs(CarPos.Z-10.032)>.02 ||
		Run<-.014 || Run>2*Arcade::FMechanism::Span+.014)
	{
		Error=TEXT("carriage left the rail"); return;
	}
	if (!Device.Moving())
	{
		if (Phase!=1 || !bReturned || Run>.025 || Return<2.53 || Sweep<2.68 || Runs<37)
		{
			Error=TEXT("an incomplete round trip"); return;
		}
		if (Dwell>6.352) { Next(); }
		return;
	}
	if (!Device.At(Card,Plot)) { Error=TEXT("model active in another arcade"); return; }
	++Runs;
	if (Device.Returning)
	{
		if (Id==266 && Card.Step()!=EStep::Signed) { Error=TEXT("time check stayed unsigned"); return; }
		bReceipt=Card.Step()==EStep::Signed;
		bReturned=true;
		Return=FMath::Max(Return,Sweep-Run);
		if (Dwell>1.038) { Photo(Directory,TEXT("signature"),true); }
	}
	else
	{
		Sweep=FMath::Max(Sweep,Run);
		if (Run>1.179) { Photo(Directory,TEXT("crossing")); }
		if (Use==EUse::Receipt && Dwell>6.529) { Press(EUse::Receipt); }
		else if (Use==EUse::Receipt && Dwell>5.91) { Photo(Directory,TEXT("signed"),true); }
	}
}

// The two tea tables are public. A visitor may have taken a seat
// during the walk up to the shop. Walk around the table to another
// chair using the same open-slot inventory as the interaction prompt.
void FSpaceArcadeTake::FindFreeChair(const ASpaceSite& Site,const FVector& Position)
{
	if (VisitedChairs>=4 || !Route.IsValidIndex(Leg+1) || !Leg) { return; }
	const auto* Hall=Site.Arcades()->Find(Plot);
	if (!Hall) { return; }
	auto World=[&](double X,double Y,double Z=4.4)
	{
		return Site.ToWorld(Hall->InSite({X,Y,Z}));
	};
	const auto& Slots=Site.SmartObjects();
	auto Available=[&](FVector Aim)
	{
		bool bOpen=false;
		Slots.VisitOpenSlots(Aim,1.94f,ESpaceSmartSlotKind::SitLoungeLow,true,[&](int32 Slot,double)
		{
			FSpaceSmartObjectClaim Seat;
			if (Slots.GetSlotInfo(Slot,Seat) && Seat.bHasSeatHip &&
				Seat.PartId==TEXT("mkhs_designer_accent_armchair_1m") && (Seat.SeatHipWorldCm-Aim).Size()<83.)
			{
				bOpen=true;
			}
		});
		return bOpen;
	};
	if (Available(Route[Leg].Look)) { return; }

	for (int32 Candidate=0; Candidate<4; ++Candidate)
	{
		const double Side=Candidate>=2 ? -1. : 1.;
		const bool bOuter=(Candidate%2)==0;
		const double X=Side*(bOuter ? 11.566 : 9.689);
		const FVector Target=World(Side*(bOuter ? 12.626 : 8.629),6.374,4.907);
		if ((Route[Leg].Look-Target).Size()<25. || !Available(Target)) { continue; }
		const auto Here=Hall->FromSite(FSpaceArcades::SiteM(Site,Position));
		const FVector Start=Route[Leg-1].Floor;
		const FVector Mark=World(X,6.374);
		const FVector StepBack=World(Here.X,3.362);
		const FVector Corner=World(X,3.362);
		Expected-=FVector::VectorPlaneProject(Route[Leg].Floor-Start,Up).Size();
		Expected+=FVector::VectorPlaneProject(Position-Start,Up).Size();
		Expected+=FVector::VectorPlaneProject(StepBack-Position,Up).Size()+(Corner-StepBack).Size()+(Mark-Corner).Size();
		Route[Leg].Floor=Route[Leg+1].Floor=Mark;
		Route[Leg].Look=Target;
		Route[Leg+1].Look=World(10.627*Side,6.374,5.332);
		Route.Insert(FPoint{Corner,Mark,.0,TEXT("around")},Leg);
		if (FVector::VectorPlaneProject(StepBack-Position,Up).Size()>12.)
		{
			Route.Insert(FPoint{StepBack,Corner,.0,TEXT("aisle")},Leg);
		}
		++VisitedChairs;
		bArrived=false;
		Approach=Dwell=.0;
		return;
	}
}

void FSpaceArcadeTake::Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt)
{
	ASpaceCharacter::FCommands Input;
	Walker.Script=Input;
	if (Finished() || !Route.IsValidIndex(Leg)) { return; }
	auto* Site=Town.Get();
	const auto* Hall=Site ? Site->Arcades() : nullptr;
	if (!Hall || !Site->TernHouse() || Site->IsHidden() || Walker.IsDown())
	{
		Error=TEXT("site or visitor unavailable"); return;
	}
	Elapsed+=Dt;
	if (Marks>Books && Hall->Bookmark.Plot && !Game.Menu().IsOpen() && !bGuided)
	{
		FString Title,Hint;
		double Pointer=.0;
		bGuided=Hall->PressHint(*Site,Walker,Title,Hint,Pointer) && !Title.IsEmpty() && !Hint.IsEmpty()
			&& FMath::IsFinite(Pointer) && FMath::Abs(Pointer)<=180.01;
		if (bGuided) { Photo(Directory,TEXT("guided"),true); }
	}
	const auto Foot=ArcadeTake::Feet(Walker,Up);
	if (Route[Leg].Act==EAct::Seat && !bUse) { FindFreeChair(*Site,Foot); }
	const auto& Mark=Route[Leg];
	if (!bUse || (Mark.Act!=EAct::Lift && Mark.Act!=EAct::Seat && Mark.Act!=EAct::Transfer))
	{
		Survey(Walker,Foot,Dt);
	}
	if (!Error.IsEmpty()) { return; }
	if (bUse) { Operate(Game,Walker,Directory,Dt); return; }
	if (Walker.IsInSmartObjectSlot() || Game.Menu().IsOpen()) { Error=TEXT("early interaction"); return; }
	const auto View=Walker.LookDirection().GetSafeNormal();
	const auto Eye=Walker.InteractionHeadCm();
	const auto Ahead=FVector::VectorPlaneProject(View,Up).GetSafeNormal();
	const auto Right=Up.Cross(Ahead);
	const auto From=Leg && !ArcadeWalk::Discontinuity(Route[Leg-1].Act) ? Route[Leg-1].Floor : Mark.Floor;
	const auto Flat=FVector::VectorPlaneProject(Mark.Floor-From,Up);
	const auto Delta=FVector::VectorPlaneProject(Mark.Floor-Foot,Up);
	const double Gap=Delta.Size();
	const bool LookingAround=Mark.Hold>.0;
	Approach+=Dt;
	if (Approach>7.886+Mark.Hold+Flat.Size()/103.)
	{
		const auto P=FSpaceArcades::SiteM(*Site,Foot);
		Error=FString::Printf(TEXT("stalled at %d/%s gap=%.0fcm (%.2f %.2f %.2f) aiming=%d worker=%d"),
			Leg,*Mark.Tag,Gap,P.X,P.Y,P.Z,int(Hall->Target(*Site,Walker)),Attendant.IsValid());
		return;
	}
	bArrived|=Gap<(LookingAround ? 6.2 : 10.6);
	FVector Aim=View;
	if (!bArrived)
	{
		const auto D=Delta.GetSafeNormal();
		const auto Slope=Up.Dot(Mark.Floor-From)/FMath::Max(1.,Flat.Size());
		const double Speed=FMath::Clamp(Gap/(LookingAround ? 56. : 38.),.218,1.);
		Input.bWalk=!ArcadeWalk::Boulevard(Flat.Size(),Slope,Gap,D.Dot(Ahead),Approach);
		Input.Forward=D.Dot(Ahead)*Speed;
		Input.Right=D.Dot(Right)*Speed;
		Aim=(D+Up*(Slope*.581-.065)).GetSafeNormal();
	}
	if (LookingAround && (bArrived || Gap<129.))
	{
		if (Mark.Talks() && bCrew && !Attendant.IsValid())
		{
			if (Mark.Act==EAct::Deliver || Mark.Act==EAct::Mail)
			{
				for (const auto& Entry:Site->Folk())
				{
					auto* Local=Cast<ASpaceNpc>(Entry.Get());
					if (IsValid(Local) && (Local->WorkPost()-Mark.Floor).Size()<301.
						&& (Mark.Act==EAct::Mail ? Hall->FreightClerk(*Local)
							: Site->TernHouse()->Job(*Site,Local->WorkPost())==FSpaceTernHouse::EPost::Clerk))
					{
						Attendant=Local;
						break;
					}
				}
			}
			else { Attendant=Hall->Attendant(*Site,Plot,Mark.Side); }
		}
		const auto Target=Attendant.IsValid() ? Attendant->TalkPoint() : Mark.Look;
		Aim=(Target-Eye).GetSafeNormal();
	}
	const auto Limit=2.627*Dt;
	auto Pitch=[&](const FVector& V){ return FMath::Asin(FMath::Clamp(V.Dot(Up),-1.,1.)); };
	Input.YawRad=FMath::Clamp(FMath::Atan2(Aim.Dot(Right),Aim.Dot(Ahead)),-Limit,Limit);
	Input.PitchRad=FMath::Clamp(Pitch(Aim)-Pitch(View),-Limit,Limit);
	if (bArrived && !LookingAround) { Next(); }
	else if (bArrived && View.Dot(Aim)>.995)
	{
		Dwell+=Dt;
		if (Dwell>Mark.Hold*.736) { Photo(Directory,Mark.Tag); }
		if (Dwell>Mark.Hold)
		{
			if (Mark.Act==EAct::Walk) { Next(); }
			else if (Mark.Act==EAct::Call || Mark.Act==EAct::Lift) { bUse=true; Dwell=.0; }
			else if (Looking(Game,Walker))
			{
				if (Mark.Act==EAct::Parcel)
				{
					bool Visible=false;
					for (const auto& D:Hall->Displays)
					{
						Visible|=D.Kind==FSpaceArcades::EPart::Parcel && D.Plot==Plot && D.Side==Mark.Side
							&& D.Mesh.IsValid() && D.Mesh->IsVisible();
					}
					if (!Visible || !Hall->Order.Current(Game.ArcadeCard())) { Error=TEXT("empty tray"); return; }
				}
				Input.bUse=bUse=true;
				Dwell=.0;
			}
		}
	}
	Walker.Script=Input;
}

bool FSpaceArcadeTake::Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const
{
	Walker.Script=ASpaceCharacter::FCommands();
	if (!Town.IsValid() || !Town->Arcades() || Route.IsEmpty()) { return false; }
	const auto& Card=Game.ArcadeCard();
	const auto* Hall=Town->Arcades();
	const FVector Delta=ArcadeTake::Feet(Walker,Up)-Route.Last().Floor;
	const double Gap=FVector::VectorPlaneProject(Delta,Up).Size();
	const double Z=Delta.Dot(Up);
	const double Look=Walker.LookDirection().Dot((Route.Last().Look-Walker.InteractionHeadCm()).GetSafeNormal());
	const bool Shopping=Id==261 || Id==267 || Id>=268;
	const bool Upper=Id==264 || Id==266;
	const bool Climb=Upper || Id==263 || Id==265 || Id>=268;
	const bool Customer=bCrew && Shopping;
	const int64 Net=static_cast<int64>(Game.Books().Credits())-Initial;
	int32 Chats=0;
	for (const auto& Mark:Route) { Chats+=int32(Mark.Talks() && bCrew); }
	const bool Walked=Error.IsEmpty() && Leg==Route.Num() && Gap<22. && FMath::Abs(Z)<15.
		&& Look>.943 && Travel>Expected*.886 && Travel<Expected*1.246 && Height<38. && Jump<108.
		&& !Walker.GetCharacterMovement()->IsFalling() && !Walker.IsDown()
		&& !Game.Menu().IsOpen() && !Walker.IsInSmartObjectSlot();
	const bool Flights=!Climb || (Tread<24.5 && FloorSamples>22 && High-Low>(Upper ? 818. : 416.));
	const bool Checkout=Parties==Chats && Net==-Paid && Stay==Game.Guest().Revision() && !Hall->Order.Pending()
		&& (!Customer || (Parcels==1 && Paid>0 && bHold && bAgain))
		&& (!bCrew || (Id!=260 && Id!=262) || (bHold && Cancellations==1 && !Parcels));
	const bool Process=(!Upper || bReturned) && ((Id!=265 && Id!=266) || (bEarly && Readings==1))
		&& (Id!=266 || (bRoom && bDelivered && bReceipt && Card.IsMember()))
		&& (Id!=267 || (bBagService && (!bCrew || bClerk) && (!bMember || (BagMoves==2 && (!bCrew || bStamped)))));
	int32 Wanted=0;
	int32 Pages=Collected;
	for (const auto& Stop:Route)
	{
		if (Stop.Act!=EAct::Proof) { continue; }
		++Wanted;
		Pages|=1<<Hall->Find(Plot)->Shop(Stop.Side);
	}
	const bool Printed=Printing==Wanted && Inks==NewStamps && Card.Album()==Pages
		&& (!Wanted || Card.Plates()<6 || bPanorama) && Marks==Books && (Marks==0 || bGuided);
	const bool Passed=Walked && Flights && Checkout && Process && Printed && bClock
		&& (Id!=256 || (bMoved && bRide && Rise>1581. && Drift<5.8 && Slip<8.1))
		&& ((Id!=257 && Id!=259 && Id!=267) || (bSent && bLanded)) && (Id!=258 || bRoom) && (Id!=263 || (bSeat && bLeft));
	static const TCHAR* const Labels[]={TEXT("terminal"),TEXT("waterbus"),TEXT("quay_guest"),TEXT("uptown"),
		TEXT("reserve"),TEXT("tailor"),TEXT("walkout"),TEXT("fitting"),
		TEXT("model"),TEXT("regulator"),TEXT("house_time"),TEXT("discount"),
		TEXT("neon"),TEXT("central"),TEXT("atlas"),TEXT("summit")};
	Note+=FString::Printf(TEXT(", %s=%d plot=%d legs=%d/%d travel=%.1f/%.1fm xy=%.1f z=%+.1f look=%.3f max_floor=%.1f@%d tread=%.1f/%d jump=%.1f height=%.2fm crew=%d talks=%d/%d prices=%d paid=%d cancel=%d pickup=%d again=%d slip=%d old_member=%d stamp=%d receipts=%d clock=%d secs=%.1f prompt=%s %s"),
		Labels[Id-256],Passed,Plot,Leg,Route.Num(),Travel*.01,Expected*.01,Gap,Z,Look,Height,WorstLeg,Tread,FloorSamples,Jump,
		(High-Low)*.01,bCrew,Parties,Chats,ShopChecks,Paid,Cancellations,Parcels,bAgain,int(Card.Step()),bMember,bStamped,
		Card.Purchases(),bClock,Elapsed,*Walker.FocusPrompt(),*Error);
	if (FloorSamples>0) { Note+=FString::Printf(TEXT(", ramp=%.1f"),Ramp); }
	if (bSent) { Note+=FString::Printf(TEXT(", transfer=%d/%d"),bSent,bLanded); }
	if (Wanted)
	{
		Note+=FString::Printf(TEXT(", presses=%d/%d correct=%d retries=%d guides=%d/%d prints=%d panorama=%d"),
			Printing,Wanted,NewStamps,Inks,Books,Marks,Card.Album(),bPanorama);
	}
	if (Id==263) { Note+=FString::Printf(TEXT(", other_chair=%d sit=%d leave=%d"),VisitedChairs,bSeat,bLeft); }
	if (Id==267) { Note+=FString::Printf(TEXT(", dispatch=%d clerk=%d bags=%d"),bBagService,bClerk,BagMoves); }
	if (Id==256) { Note+=FString::Printf(TEXT(", call=%d ride=%d rise=%.1f drift=%.1f floor=%.1f"),bCall,bRide,Rise,Drift,Slip); }
	if (Id>=264 && Id<=266)
	{
		Note+=FString::Printf(TEXT(", early=%d pointer=%.1f rail=%.2f/%.2fm samples=%d reception=%d"),bEarly,Hand,Sweep,Return,Runs,bDelivered);
	}
	if (!Passed && Game.Menu().IsOpen()) { Game.Menu().Close(); }
	return Passed;
}
