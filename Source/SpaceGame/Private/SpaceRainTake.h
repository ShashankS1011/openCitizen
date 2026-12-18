#pragma once

#include "CoreMinimal.h"
#include "SpaceRainWalk.h"

struct FSpaceRainTake
{
	static bool IsScenario(int32 Id) { return Id>=222 && Id<=229; }
	bool Begin(class ASpaceGameMode& Game,int32 Scenario,class ASpaceSite& Site,FVector& Feet,FVector& Heading,FString& Note);
	void Walk(ASpaceGameMode& Game,class ASpaceCharacter& Walker,const FString& Directory,double Dt);
	bool Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const;
	bool Finished() const { return !Error.IsEmpty() || (!Route.IsEmpty() && Leg==Route.Num()); }

private:
	struct FPoint
	{
		RainWalk::Mark Mark;
		FVector Floor,Look;
	};
	TWeakObjectPtr<ASpaceSite> Town;
	TWeakObjectPtr<class ASpaceNpc> Worker;
	TArray<FPoint> Route;
	FVector Last=FVector::ZeroVector,Up=FVector::UpVector;
	FString Error;
	TSet<FString> Photos;
	int64 Initial=0;
	int32 Id=0,Leg=0,Basin=0,Served=0,Choice=0,LastDial=-1,BeforeErrors=0;
	int32 Staff=0,Actions=0,WorstLeg=-1,Treads=0,Sips=0;
	int32 Turns=0,Misses=0,Used=0;
	double Clock=0.,Approach=0.,Dwell=0.,Waiting=0.,BeforeTime=0.;
	double Expected=0.,Travel=0.,Idle=0.,Low=0.,Peak=0.,Floor=0.,MaxStep=0.,TreadError=0.;
	double PitchHigh=0.,PitchLow=0.,Stalled=0.,LastSip=-1.,Selected=-1.;
	bool bCrew=false,bArrived=false,bUse=false,bOpened=false,bClosing=false,bServed=false,bSeat=false,bRise=false;
	bool bSealed=false,bPaid=false,bReturned=false,bMeasured=false,bDelivered=false,bIncorrect=false;
	void Plan(int32 Outlet);
	void Photo(const FString& Directory,const FString& Tag,bool bUI=false);
	void Next();
	void Speak(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory);
	void Operate(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt);
	void Survey(ASpaceCharacter& Walker,const FVector& Foot,double Dt);
};
