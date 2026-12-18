#pragma once

#include "CoreMinimal.h"

class ASpaceGameMode;
class ASpaceCharacter;
class ASpaceSite;
class ASpaceNpc;
class ASpaceShip;
struct FSpaceShuttle;

// Each take starts on a deck. Walk, talk, receive the letter, sit down,
// look around, try the belt, stand and cross the gate under player input.
struct FSpaceShuttleTake
{
	static bool IsScenario(int32 Id) { return Id>=208 && Id<=215; }
	bool Begin(ASpaceGameMode& Game,int32 Scenario,ASpaceSite*& Site,FVector& Start,FVector& Facing,FString& Note);
	void Walk(ASpaceGameMode& Game,ASpaceCharacter& Walker,const FString& Directory,double Dt);
	bool Finish(ASpaceGameMode& Game,ASpaceCharacter& Walker,FString& Note) const;
	bool Finished() const { return !Error.IsEmpty() || (!Path.IsEmpty() && Leg==Path.Num()); }

private:
	enum class EAct { Walk, Fare, Cover, Printer, Carry, Send, Board, Cancel, Ticket };
	struct FMark
	{
		FVector At;
		FVector Face;
		FString Photo;
		double Hold;
		EAct Act;
		int32 Port;
	};
	TArray<FMark> Path;
	TSet<FString> Photos;
	TWeakObjectPtr<ASpaceNpc> Clerk;
	TWeakObjectPtr<ASpaceShip> Ship;
	FString Error, Bay;
	FVector ShipAt=FVector::ZeroVector;
	double VesselDrift=0.;
	int32 Unmoored=0;
	FVector Last=FVector::ZeroVector;
	FVector PreviousAim=FVector::ZeroVector;
	unsigned Trips=0, Revision=0;
	int64 Initial=0;
	int32 Id=0, From=0, Leg=0, Dock=INDEX_NONE, Choice=0, Clerks=0, Letters=0, Cases=0, Tickets=0;
	int32 Saw=0, Held=0, AirFrames=0, Failures=0;
	double Clock=0., Elapsed=0., Dwell=0., Expected=0., Travel=0., WorstFloor=0., WorstStep=0.;
	double StepSeconds=0., WorstRise=0., WorstStride=0., Speaking=0.;
	int32 StepLeg=INDEX_NONE;
	double Aboard=0., Slip=0., Gaze=0., GazeChange=0., AirTime=0., FlightM=0., ExitGap=0.;
	double SightLow=1.e5, SightHigh=0., Furthest=0.;
	bool bNoCrew=false, bReply=false, bArrived=false, bUse=false, bExit=false, bSeated=false, bView=false;
	bool bTried=false, bTravel=false, bDoor=false;
	bool bChartAsk=false, bChartSeen=false, bCardExit=false, bFinalRead=false, bFinalDismiss=false;
	double ReadingFor=0.;
	void Next();
	void Photo(const FString& Directory,const FString& Label,bool bUI=false);
	void Visit(ASpaceGameMode& Game,FSpaceShuttle& Line,const FString& Directory,double Dt);
	void Ride(ASpaceGameMode& Game,FSpaceShuttle& Line,ASpaceCharacter& Walker,const FString& Directory,double Dt);
};
