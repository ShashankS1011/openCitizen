#include "SpaceRainHouse.h"

#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"

namespace RainFocus
{
	using Rain::EUse;
	using Rain::EPost;
	using Rain::EStep;

	static constexpr const TCHAR* Outlet[]={TEXT("Indigo"),TEXT("Kiln"),TEXT("Garden")};
	static constexpr double GaugeX[]={7.,8.963,10.929};

	static bool MeterFace(EUse Use)
	{
		return Use>=EUse::Indigo && Use<=EUse::Garden;
	}
	static int32 OutletOf(EUse Use)
	{
		return int32(Use)-int32(EUse::Indigo);
	}

	// Look at an actual control, not an invisible region around it. A
	// front check plus an eye ray prevents toggling a valve through the
	// outer wall or collecting tea from the floor below.
	struct FPick
	{
		const ASpaceSite& Site;
		const ASpaceCharacter& Viewer;
		const FVector Origin;
		const FVector Aim;
		double Best=-2.;
		EUse Use=EUse::None;
		explicit FPick(const ASpaceSite& Here,const ASpaceCharacter& By)
			:Site(Here),Viewer(By),Origin(By.InteractionHeadCm()),Aim(By.InteractionAim().GetSafeNormal()) {}

		void Test(EUse Item,FVector At,double Reach,double Limit=.871)
		{
			const FVector Delta=FSpaceRainHouse::World(Site,At)-Origin;
			const double Sq=Delta.SizeSquared();
			if (Sq>Reach*Reach*10000. || Sq<16.) { return; }
			const double Len=FMath::Sqrt(Sq);
			const double Facing=Aim.Dot(Delta)/Len;
			if (Facing<Limit && !(Len<72. && Facing>Limit-.192)) { return; }
			const double Score=Facing-Len*.00019;
			if (Score<=Best) { return; }
			FCollisionQueryParams Params(SCENE_QUERY_STAT(RainStation),true,&Viewer);
			const FVector End=Origin+Delta*(1.-FMath::Min(.18,11./Len));
			if (Site.GetWorld()->LineTraceTestByChannel(Origin,End,ECC_Visibility,Params)) { return; }
			Best=Score;
			Use=Item;
		}
	};
}

ASpaceSite* FSpaceRainHouse::Focus(const ASpaceCharacter& By,FString& Label)
{
	const auto* Game=By.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game) { return nullptr; }
	for (ASpaceSite* Site : Game->HelionExtraSites)
	{
		if (!IsValid(Site) || Site->IsHidden()) { continue; }
		const auto* House=Site->RainHouse();
		if (!House) { continue; }
		const auto Item=House->Prompt(*Site,By);
		if (Item.IsEmpty()) { continue; }
		Label=Item;
		return Site;
	}
	return nullptr;
}

Rain::EUse FSpaceRainHouse::Target(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	using namespace RainFocus;
	if (!Present(Site,By) || By.IsCarrying() || By.IsInSmartObjectSlot()
		|| (Meter.Active() && !SamePilot(Site,By))) { return EUse::None; }
	const FVector Eye=Local(Site,By.InteractionHeadCm());
	if (Eye.X<-4. || Eye.X>12.562 || Eye.Y<-3.163 || Eye.Y>19.) { return EUse::None; }
	FPick Pick(Site,By);
	if (Eye.Z>.34 && Eye.Z<3.07)
	{
		if (Eye.Y<1.86)
		{
			if (Eye.X<-.876 && Eye.X>-3.367)
			{
				if (Meter.Active() && Meter.Step!=EStep::Delivered)
				{
					// The open ledger below the three public slips can
					// release an order even if the clerk is unavailable.
					Pick.Test(EUse::Return,{-3.181,-.505,.966},2.106,.98);
				}
				for (double D : {-.568,.0,.568})
				{
					Pick.Test(EUse::Orders,{-3.337,.061+D,1.378},2.48,.801);
					Pick.Test(EUse::Orders,{-3.337,.061+D,1.992},2.38);
				}
			}
			if (Eye.X>4.347 && Eye.Y>-2.262)
			{
				const FVector Spindle(6.824,-.327,1.298);
				const FVector Near=(Eye-Spindle).GetSafeNormal2D();
				Pick.Test(EUse::Wheel,Spindle+Near*.354,2.414,.779);
			}
		}
		if (Eye.Y>10.99 && Eye.Y<14.196 && Eye.X>-.478)
		{
			Pick.Test(EUse::Dial,{2.097,11.292,1.426},2.596,.745);
			Pick.Test(EUse::Dial,{2.097,11.177,2.251},2.581,.882);
			Pick.Test(EUse::Dial,{3.05,11.153,2.319},2.352,.867);
		}
		if (Eye.Y>14.454 && Eye.Y<18.167)
		{
			if (Eye.X>-2.586 && Eye.X<-.098) { Pick.Test(EUse::Loom,{-2.473,16.394,1.49},2.518,.786); }
			if (Eye.Y<17.563)
			{
				Pick.Test(EUse::Book,{.931,17.361,1.231},2.261,.829);
				Pick.Test(EUse::Book,{-.119,17.523,1.362},2.213,.85);
			}
		}
	}
	else if (Eye.Z<-.368 && Eye.Z>-3.15)
	{
		if (Eye.X>5.633 && Eye.Y>11.228 && Eye.Y<14.083)
		{
			for (int32 I=0;I<3;++I)
			{
				if (Meter.Opening() && I!=Meter.Ticket.Outlet) { continue; }
				const auto Item=static_cast<EUse>(int32(EUse::Indigo)+I);
				const double X=GaugeX[I];
				const double Cone=Meter.Opening() ? .615 : .814;
				Pick.Test(Item,{X,11.337,-2.077},2.681,Cone);
				Pick.Test(Item,{X,11.359,-1.529},2.681,Cone);
				Pick.Test(Item,{X-.508,11.496,-1.911},2.671,Cone);
			}
		}
		if (Eye.X<2.368 && Eye.Y>11.461)
		{
			Pick.Test(EUse::Press,{.128,11.635,-1.862},2.487,.786);
		}
		if (Eye.X>2.798 && Eye.X<5.979 && Eye.Y>14.46 && Eye.Y<17.392)
		{
			Pick.Test(EUse::Weigh,{4.445,17.403,-2.008},2.461,.827);
		}
	}
	else if (Eye.Z>4.07 && Eye.Z<6.515)
	{
		if (Eye.X>4.881 && Eye.Y>14.566 && Eye.Y<17.42)
		{
			Pick.Test(EUse::WindPress,{5.966,17.154,4.349},2.58,.818);
			Pick.Test(EUse::WindPress,{5.957,17.729,5.328},2.569,.857);
		}
		if (Eye.Y>4.35 && Eye.Y<5.715 && Eye.X>-.137 && Eye.X<3.79 &&
			(Meter.Step==EStep::Delivered || (Meter.Step==EStep::Sealed && Meter.Ticket.Recipient()==EPost::Server)))
		{
			// The ceramic tray is a fallback for an absent server. Don't
			// intercept the regular conversation or the live drink handoff.
			Pick.Test(EUse::Tea,{1.943,4.414,4.861},1.918,.818);
			if (Pick.Use==EUse::Tea && Attendant(Site,EPost::Server)) { return EUse::None; }
		}
	}
	return Pick.Use;
}

FString FSpaceRainHouse::Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	using namespace RainFocus;
	const EUse Item=Target(Site,By);
	if (Item==EUse::None) { return {}; }
	const double T=Site.GetWorld()->GetAudioTimeSeconds();
	if (MeterFace(Item))
	{
		const int32 I=OutletOf(Item);
		if (!Meter.Active()) { return FString::Printf(TEXT("%s basin   /   Get a water slip upstairs"),Outlet[I]); }
		if (Meter.Opening())
		{
			const TCHAR* Act=Meter.CanClose() ? TEXT("CLOSE NOW") : TEXT("Close tap");
			return FString::Printf(TEXT("%s   /   %.1f of %d measures"),Act,Meter.Level,Meter.Ticket.Measures);
		}
		if (Meter.Step!=EStep::Issued) { return Hint(); }
		if (!Meter.Settled(T)) { return TEXT("Let the glass drain"); }
		if (!Meter.Selected()) { return TEXT("Set the water clock upstairs"); }
		if (Meter.Ticket.Outlet!=I)
		{
			return FString::Printf(TEXT("%s basin   /   Your slip is for %s"),Outlet[I],Outlet[Meter.Ticket.Outlet]);
		}
		return FString::Printf(TEXT("Open %s tap   /   Close at %d"),Outlet[I],Meter.Ticket.Measures);
	}
	const auto Drop=[&](EPost Who)
	{
		return Meter.Step==EStep::Sealed && Meter.Ticket.Recipient()==Who && !Attendant(Site,Who);
	};
	switch (Item)
	{
	case EUse::Return: return TEXT("Return your slip   /   Release order");
	case EUse::Orders:
	{
		if (Meter.Active()) { return TEXT("Read order   /   ")+TicketText(); }
		if (!Meter.Ready(T)) { return FString::Printf(TEXT("Well recovering   /   %d s"),FMath::CeilToInt(Meter.Cooldown(T))); }
		const auto Order=Quote(Site);
		return FString::Printf(TEXT("Take %s slip   /   %d measures for a cup of tea"),Outlet[Order.Outlet],Order.Measures);
	}
	case EUse::Dial:
		if (Meter.Step!=EStep::Ready && Meter.Step!=EStep::Issued) { return Hint(); }
		if (Meter.Selected()) { return FString::Printf(TEXT("Set to %s   /   Turn to %s"),Outlet[Meter.Dial],Outlet[(Meter.Dial+1)%3]); }
		if (Meter.Active())
		{
			return FString::Printf(TEXT("Turn to %s   /   Need %s"),Outlet[(Meter.Dial+1)%3],Outlet[Meter.Ticket.Outlet]);
		}
		return FString::Printf(TEXT("Turn water clock   /   %s"),Outlet[Meter.Dial]);
	case EUse::Press:
		if (Meter.Step==EStep::Measured) { return TEXT("Seal the slip   /   ")+TicketText(); }
		return Meter.Active() ? Hint() : TEXT("Read the instructions on the seal press");
	case EUse::Book:
		return Drop(EPost::Weaver) ? TEXT("Leave the sealed Indigo slip in the daybook") : TEXT("Read the weaver's daybook");
	case EUse::Weigh:
		return Drop(EPost::Potter) ? TEXT("Leave the sealed Kiln slip by the scales") : TEXT("Inspect the glaze weights");
	case EUse::Tea:
		return Meter.Step==EStep::Delivered ? TEXT("Collect your tea from the tray") : TEXT("Leave the sealed Garden slip on the tray");
	case EUse::WindPress: return TEXT("Check the wind press");
	case EUse::Loom: return TEXT("Work the loom treadle");
	case EUse::Wheel: return TEXT("Spin the potter's wheel");
	default: return {};
	}
}

bool FSpaceRainHouse::Request(ASpaceSite& Site,ASpaceCharacter& By)
{
	using namespace RainFocus;
	using Rain::EEvent;
	const auto Item=Target(Site,By);
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (Item==EUse::None || !Game) { return false; }
	const double T=Site.GetWorld()->GetAudioTimeSeconds();
	LastUse=Item;
	UsedAt=T;
	EEvent Event=Meter.Advance(T);
	if (Event!=EEvent::None) { OnEvent(*Game,Site,Event,T); return true; }
	if (MeterFace(Item))
	{
		Event=Meter.Tap(T,OutletOf(Item));
	}
	else if (Item==EUse::Orders && Meter.Ready(T))
	{
		Event=Act(*Game,Site,ETask::Accept,EPost::Clerk,nullptr,Quote(Site),T);
	}
	else if (Item==EUse::Return)
	{
		Event=Act(*Game,Site,ETask::Cancel,EPost::Clerk,nullptr,Meter.Ticket,T);
	}
	else if (Item==EUse::Dial) { Event=Meter.Turn(T); }
	else if (Item==EUse::Press) { Event=Meter.Press(T); }
	else if (Item==EUse::Tea || Item==EUse::Book || Item==EUse::Weigh)
	{
		const EPost Recipient=Item==EUse::Tea ? EPost::Server : Item==EUse::Weigh ? EPost::Potter : EPost::Weaver;
		if (Meter.Step==EStep::Sealed && Meter.Ticket.Recipient()==Recipient && !Attendant(Site,Recipient))
		{
			Event=Act(*Game,Site,ETask::Post,Recipient,nullptr,Meter.Ticket,T);
		}
		else if (Item==EUse::Tea && !Attendant(Site,EPost::Server))
		{
			Event=Act(*Game,Site,ETask::Drink,Recipient,nullptr,Meter.Ticket,T);
			if (Event==EEvent::None) { Game->Announce(TEXT("Finish your drink before collecting the tea.")); return true; }
		}
	}
	if (Event!=EEvent::None) { OnEvent(*Game,Site,Event,T); return true; }

	// Give the workshops a use outside an order. The model, cloth and
	// water stains all refer to things a worker at the site can remember.
	FString Line;
	switch (Item)
	{
	case EUse::Book:
		Line=bReadAlbum
			? TEXT("Two smaller hands drew the sail again, this time over a diamond from the bridge runner.")
			: TEXT("First launch. A red scrap of sail, a puddle on the floor and a patch on the little boat.");
		bReadAlbum=true;
		break;
	case EUse::Press:
		Line=Meter.Active() ? Hint() : TEXT("Make a mark   /   Close the tap at the line on your slip, then press the slip into the cool wax here.");
		break;
	case EUse::Weigh:
		Line=TEXT("Glaze ledger   /   Six weights of ash to one of blue glass. Set aside the cracked cups for mint.");
		break;
	case EUse::WindPress:
		Line=bReadGarden ? TEXT("The potter's cups catch the last drops. Wind Tea is across the roof.")
			: TEXT("The windcatcher cools the cistern. Its overflow feeds the mint beds under the flags.");
		bReadGarden=true;
		break;
	case EUse::Wheel:
		WheelAt=T;
		Line=bReadPot ? TEXT("A shallow crescent in the glaze catches the light with every turn.")
			: TEXT("The urn turns on a brass spindle. Someone pressed a thumb into the wet clay.");
		bReadPot=true;
		break;
	case EUse::Loom:
		ShuttleAt=T;
		Line=bReadLoom ? TEXT("The shuttle runs on a polished strip of wood, bright from years of work.")
			: TEXT("The weaver's blue thread matches the patched diamond on the bridge.");
		bReadLoom=true;
		break;
	case EUse::Orders:
		Line=Meter.Active() ? TicketText()+TEXT("   /   ")+Hint() : TEXT("The next order will be posted when the well refills.");
		break;
	default: Line=Hint(); break;
	}
	Game->Announce(Line);
	return true;
}

