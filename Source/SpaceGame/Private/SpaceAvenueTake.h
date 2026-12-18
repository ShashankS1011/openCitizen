#pragma once

#include "CoreMinimal.h"
#include "SpaceStreetWalk.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class ASpaceSite;
class FSpaceStreetLife;

struct FSpaceAvenueTake
{
	static bool IsScenario(int32 Id) { return Id>=292 && Id<=307; }
	bool Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note);
	void Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt);
	bool Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const;
	bool Finished() const { return !Error.IsEmpty() || (!Route.IsEmpty() && Leg==Route.Num()); }

private:
	using EAct=StreetWalk::EAct;
	struct FPoint
	{
		FVector Floor,Look;
		FString Tag;
		double Hold=.0;
		EAct Act=EAct::Walk;
		int32 Code=0;
		bool Speaks() const { return Act>=EAct::Volunteer; }
		bool Observes() const
		{
			return Act==EAct::WaitGap || Act==EAct::WaitBrake || Act==EAct::WaitAway ||
				Act==EAct::HoldLid || Act==EAct::Depart;
		}
	};
	TArray<FPoint> Route;
	TSet<FString> Photos;
	TWeakObjectPtr<ASpaceSite> Town;
	TWeakObjectPtr<ASpaceNpc> Attendant;
	FString Error;
	int32 Id=0,Leg=0,Phase=0,Talks=0,Uses=0,Acks=0,Green=0,WorstLeg=-1,StartingBook=0;
	int32 YieldIndex=INDEX_NONE,Moving=0,Lights=0,Pedestrians=0,Seen=0,Reading=0,Mixed=0;
	int32 WheelCycles=0,VanIndex=INDEX_NONE,Seat=0,Pressed=0,Requests=0;
	int32 Scan=0;
	int64 Credits=0;
	unsigned HoldStart=0,ReleaseStart=0,StartRequest=0;
	bool bCrew=false,bArrived=false,bUse=false,bBrake=false,bRelease=false;
	bool bEarly=false,bClear=false,bBack=false,bCrank=false,bReply=false,bTicket=false;
	bool bTube=false,bLetter=false,bSent=false,bAway=false,bDoor=false,bDelivery=false;
	bool bSeatEntry=false,bLeave=false,bStood=false,bWrong=false,bRight=false,bClose=false;
	double Elapsed=.0,Dwell=.0,Approach=.0,Waiting=.0,Travel=.0,Expected=.0,Jump=.0;
	double Height=.0,Ramp=.0,Tread=.0,Top=.0,Low=.0,Before=.0,Closest=1000.,Spent=.0;
	double Roller=.0,Flight=.0,Traffic=.0,Distance=.0;
	double JumpDt=.0,PrevDt=.0,SlowDt=.0;
	int32 JumpAt=-1;
	FVector Last=FVector::ZeroVector,Up=FVector::UpVector;
	void Next();
	void Photo(const FString& Directory,const FString& Tag,bool UI=false);
	void Observe(const FSpaceStreetLife& Life,const ASpaceCharacter& Walker,const FVector& Foot,double Dt);
	bool Focus(ASpaceCharacter& Walker,const FSpaceStreetLife& Life);
	void Press(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FSpaceStreetLife& Life,const FString& Directory,double Dt);
	void Answer(ASpaceGameMode& Game,const FString& Directory);
	void ChooseChair(const ASpaceSite& Site);
};
