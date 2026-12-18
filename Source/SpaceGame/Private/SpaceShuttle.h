#pragma once

#include "CoreMinimal.h"
#include "SpaceShuttleRun.h"

class ASpaceSite;
class FJsonObject;
class ASpaceGameMode;
class ASpaceCharacter;
class ASpaceNpc;
class UStaticMeshComponent;
struct FSpaceShuttleSound;
struct FSpaceMenuDetail;
struct FSpaceSmartObjectClaim;
struct FSpaceMenuPage;

/** One public cabin shared by the two ports. Warm berth components belong
 * to their sites. The moving cabin is independent of either site's culling.
 */
struct FSpaceShuttle
{
	static TSharedPtr<FSpaceShuttle> Build(ASpaceGameMode& Realm, ASpaceSite* Highport, ASpaceSite* Meridian);
	void Tick(ASpaceGameMode& Realm, double DeltaSeconds);
	static void Save(const ASpaceGameMode& Realm,const TSharedRef<FJsonObject>& Root);
	static void Load(ASpaceGameMode& Realm,const TSharedPtr<FJsonObject>& Root);
	static FSpaceShuttle* For(const ASpaceCharacter& By);
	static bool Owns(const FSpaceSmartObjectClaim& Seat);
	static bool Refresh(FSpaceSmartObjectClaim& Seat);
	static bool FindAisle(const ASpaceCharacter& By, FSpaceSmartObjectClaim& Seat);
	static bool CanStand(const ASpaceCharacter& By);
	static FVector SeatUp(const ASpaceCharacter& By);
	static FString SeatPrompt(const ASpaceCharacter& By);
	void PadControls(const ASpaceCharacter& By,double Dt,double& Yaw,double& Pitch,bool& Use) const;
	bool CardTookInput(uint64 Frame) const { return bChartOpen || (ClosedAt != 0 && ClosedAt == Frame); }
	void ReadDial(ASpaceCharacter& By);
	ASpaceSite* Focus(const ASpaceCharacter& By, FString& Prompt) const;
	bool Use(ASpaceSite& At, ASpaceCharacter& By);

	FString Greeting(const ASpaceNpc& Speaker) const;
	void Options(ASpaceGameMode& Realm,FSpaceMenuPage& Page,ASpaceNpc& Speaker);

	const Starling::Service& Status() const { return Run; }
	const Starling::Cover& Letter() const { return Mail; }
	FTransform Vessel() const;
	FTransform Room(int32 Port) const;
	bool InService() const;
	bool Sealed() const;
	double ForwardAlignment(const ASpaceCharacter* Passenger,const FVector& View) const;
	int32 Stamps(int32 Port) const;
	double ShieldAngle() const { return Shade; }
	bool IsClerk(const ASpaceNpc& Speaker,int32 Port) const { return Desk(Speaker,false)==Port; }

private:
	struct FGate
	{
		TWeakObjectPtr<ASpaceSite> Site;
		FTransform Base = FTransform::Identity;
		TWeakObjectPtr<UStaticMeshComponent> Door[2];
		TWeakObjectPtr<UStaticMeshComponent> Hand[2];
		TWeakObjectPtr<UStaticMeshComponent> Postmark[2];
		double Open=-1.;
		int32 LastMinute=INDEX_NONE;
	};
	enum class EFocus : uint8 { None, Board, Stamp, Timetable };
	FGate Ports[2];
	TWeakObjectPtr<AActor> Car;
	TWeakObjectPtr<UStaticMeshComponent> Body;
	TWeakObjectPtr<UStaticMeshComponent> Visor;
	TWeakObjectPtr<UStaticMeshComponent> Wheels;
	TWeakObjectPtr<UStaticMeshComponent> Leaf[2];
	TWeakObjectPtr<ASpaceCharacter> Guest;
	FVector LastSeatCm=FVector::ZeroVector;
	TSharedPtr<FSpaceShuttleSound> Propulsion;
	Starling::Service Run;
	Starling::Cover Mail;
	int32 Notice=INDEX_NONE;
	double LastOpening=-1., Shade=0., Lift=0.;
	bool bWaitingForClearance=false;
	bool bAway=false;
	bool bSeated=false;
	bool bFirstPerson=false;
	bool bNoCrew=false;
	bool bChartOpen=false;
	uint64 ClosedAt=0;
	double NextChart=0.;

	void SetUp(ASpaceGameMode& Realm);
	FTransform Berth(int32 Port) const;
	void Moor(int32 Port);
	void Move(ASpaceGameMode& Realm, ASpaceCharacter& Passenger);
	void Reset(ASpaceGameMode& Realm);
	void SetDoors();
	void SetStamps();
	void UpdateClock(int32 Port);
	void Report(ASpaceGameMode& Realm);
	void Sound(ASpaceGameMode& Realm, Starling::ERun Before, double Dt);
	void WorkshopSound(ASpaceGameMode& Realm,const ASpaceCharacter& Walker,double Dt);
	void StopSound();
	bool Clear() const;
	int32 Near(const ASpaceCharacter& By,double RadiusM) const;
	EFocus Pick(const ASpaceCharacter& By,int32& Port) const;
	bool Sit(ASpaceCharacter& By,int32 Port);
	int32 Desk(const ASpaceNpc& Speaker,bool bPrinter) const;
	void Receipt(ASpaceGameMode& Realm,int32 Port);
	bool AtDial(const ASpaceCharacter& By) const;
	void FlightCard(ASpaceGameMode& Realm,FSpaceMenuPage& Page);
	void ShipTicket(const ASpaceGameMode& Realm,FSpaceMenuDetail& Detail,int32 Port) const;
	void TrackCard(ASpaceGameMode& Realm,bool ForceClose=false);
	void Leaflet(ASpaceGameMode& Realm,FSpaceMenuPage& Page,int32 Port,bool bCover);
};

