#pragma once

#include "CoreMinimal.h"
#include "SpaceStreetFlow.h"
#include "SpaceStreetVisit.h"

class ASpaceCharacter;
class ASpaceGameMode;
class ASpaceNpc;
class ASpaceShip;
class ASpaceSite;
class FJsonObject;
class USceneComponent;
class UStaticMeshComponent;
struct FSpaceMenuPage;
struct FSpaceStreetAudio;
struct FSpacePaint;

// One city-local service. Removing this layer leaves the underlying
// blocks, the other overlays, and all resident and player IDs untouched.
class FSpaceStreetLife
{
public:
	using FDoc=TSharedPtr<FJsonObject>;
	using EDesk=StreetVisit::EDesk;
	using EUse=StreetVisit::EUse;
	static TSharedPtr<FSpaceStreetLife> Apply(const FString& Name,const FString& Directory,
		const FDoc& Report,int32 After);
	static ASpaceSite* Focus(const ASpaceCharacter& By,FString& Label);
	static FVector Local(const ASpaceSite& Site,FVector PointCm);
	static void Draw(const ASpaceGameMode& Game,const ASpaceCharacter& By,const FSpacePaint& Paint);
	void Start(ASpaceSite& Site);
	void Tick(ASpaceSite& Site,float DeltaSeconds);
	void Shutdown();
	void Leave();
	bool HoldForSignal(const ASpaceSite& Site,FVector Foot,FVector Way,FVector& Look);
	EDesk Desk(const ASpaceNpc& Local,bool bAtWork=true) const;
	FString Greeting(const ASpaceNpc& Person) const;
	void Options(ASpaceGameMode& Game,FSpaceMenuPage& Page,ASpaceNpc& Person);
	FString Prompt(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool Request(ASpaceSite& Site,ASpaceCharacter& By);
	int32 AddedResidents=0;
	TOptional<FVector> ChamberOriginM;

private:
	friend struct FSpaceAvenueTake;
	using FPiece=TWeakObjectPtr<UStaticMeshComponent>;
	struct FVehicle
	{
		FPiece Body,Rear,Wheel[4],Door,Bundle;
		double Distance=-1.,Slide=-1.,Speed=.0;
		bool bAwake=false,bNear=false,bBraking=false,bLift=false;
	};
	struct FHead
	{
		int32 Junction=0,Axis=0;
		FVector Origin=FVector::ZeroVector,Button=FVector::ZeroVector;
		double Yaw=.0;
		FPiece Lens[3],Walk[2];
	};
	struct FMark
	{
		EUse Use=EUse::None;
		int32 Id=INDEX_NONE;
		FVector Point=FVector::ZeroVector;
	};
	struct FItems
	{
		FPiece Cover[3],Platen,Capsule,Lever,Pointer;
	};
	bool Parse(const FDoc& Plan);
	void MoveTraffic(const ASpaceSite& Site,FVector Eye,FVector Foot);
	void UpdateAudio(ASpaceSite& Site,ASpaceGameMode& Game,const ASpaceCharacter* Walker,double Dt);
	void StopAudio();
	void ShowRoom();
	void ShowSignals();
	void Visit(ASpaceSite& Site,ASpaceCharacter& By,EDesk Place);
	bool Eligible(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	FMark Target(const ASpaceSite& Site,const ASpaceCharacter& By) const;
	bool AtCounter(const ASpaceSite& Site,const ASpaceCharacter& By,EDesk Place) const;
	double Due(bool bMail=false) const;
	StreetVisit::FSession Stop;
	SpaceStreetFlow::FTraffic Network;
	TArray<FVehicle> Vans;
	TArray<FHead> Posts;
	bool bFittedSignals = false;
	TArray<TWeakObjectPtr<USceneComponent>> Components;
	FItems Objects;
	TSharedPtr<FSpaceStreetAudio> Audio;
	TWeakObjectPtr<ASpaceCharacter> Bearer;
	TWeakObjectPtr<ASpaceShip> Ship;
	bool bHadShip=false,bReady=false,bRendering=false;
	double Wake=.0;
	unsigned Session=0,SeenSerial=0;
	uint32 SignalState=0;
	EDesk Which=EDesk::None;
	unsigned Holds=0,Releases=0,RequestCount=0;
	int32 LastRequest=INDEX_NONE,WaitingAt=INDEX_NONE;
	TWeakObjectPtr<ASpaceCharacter> WaitingVisitor;
	bool bInvited=false;
};
