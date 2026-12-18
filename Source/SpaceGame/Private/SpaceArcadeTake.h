#pragma once

#include "CoreMinimal.h"
#include "SpaceArcadeOrder.h"
#include "SpaceArcadeWalk.h"

// An on-foot visitor. Only the initial floor mark is placed by QA.
// Lifts, the ferry, checkout and hotel use ordinary player input.
struct FSpaceArcadeTake
{
	static bool IsScenario(int32 Id) { return Id>=256 && Id<=271; }
	bool Begin(class ASpaceGameMode& Game,int32 Scenario,class ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note);
	void Walk(ASpaceGameMode& Game,class ASpaceCharacter& Walker,const FString& Directory,double Dt);
	bool Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const;
	bool Finished() const { return !Error.IsEmpty() || (!Route.IsEmpty() && Leg==Route.Num()); }

private:
	using EAct=ArcadeWalk::EAct;
	struct FPoint
	{
		FVector Floor,Look;
		double Hold=.0;
		FString Tag;
		EAct Act=EAct::Walk;
		int32 Side=0;
		bool Talks() const { return Act>=EAct::Reserve; }
	};
	TArray<FPoint> Route;
	TSet<FString> Photos;
	TWeakObjectPtr<ASpaceSite> Town;
	TWeakObjectPtr<class ASpaceNpc> Attendant;
	Arcade::FOffer Offer;
	FVector Last=FVector::ZeroVector,Up=FVector::UpVector,CarFloor=FVector::ZeroVector,Landing=FVector::ZeroVector;
	FString Error;
	int32 Id=0,Leg=0,Plot=0,Desk=0,Phase=0,LiftIndex=INDEX_NONE,WorstLeg=-1;
	int32 Parties=0,Before=0,Paid=0,Guests=0,FloorSamples=0,Cancellations=0,Parcels=0,ShopChecks=0;
	int32 Readings=0,Runs=0,Needles=0,LastPhase=-1;
	int32 PackBefore=0,BagBefore=0,BagMoves=0;
	bool bBagService=false,bClerk=false;
	int32 Printing=0,Inks=0,Books=0,Marks=0,Collected=0,NewStamps=0;
	bool bPanorama=false,bGuided=false;
	unsigned Stay=0;
	int64 Initial=0;
	double Elapsed=.0,Dwell=.0,Approach=.0,Waiting=.0,Expected=.0,Travel=.0,Jump=.0;
	double Ramp=.0,Height=.0,Tread=.0,Low=.0,High=.0,Drift=.0,Slip=.0,Rise=.0;
	double Sweep=.0,Return=.0,Hand=.0,Missed=.0;
	bool bCrew=false,bArrived=false,bUse=false,bCall=false,bRide=false,bMoved=false,bSent=false,bLanded=false;
	bool bMember=false,bClock=false,bSeat=false,bLeft=false,bAgain=false,bEarly=false,bStamped=false,bReceipt=false;
	bool bDelivered=false,bReturned=false,bRoom=false,bHold=false;
	void Plan();
	int32 VisitedChairs=0;
	void FindFreeChair(const class ASpaceSite& Site,const FVector& Position);
	void Next();
	void Photo(const FString& Directory,const FString& Tag,bool bUI=false);
	void Survey(ASpaceCharacter& Walker,const FVector& Foot,double Dt);
	void Car(ASpaceCharacter& Walker,const FString& Directory,double Dt);
	void Speak(ASpaceGameMode& Game,const FString& Directory);
	void Luggage(ASpaceGameMode& Game,const FString& Directory);
	void Impression(ASpaceGameMode& Game,const FString& Directory);
	void Operate(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt);
	bool Looking(ASpaceGameMode& Game,ASpaceCharacter& Walker) const;
};
