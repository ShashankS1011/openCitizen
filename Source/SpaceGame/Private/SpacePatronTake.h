#pragma once

#include "CoreMinimal.h"
#include "SpaceChaseShot.h"

class ACameraActor;
class ASpaceNpc;
class ASpaceSite;

/** Opt-in AutoQA takes of people using the new quarters: at the tables, at the counters, behind them, and passing by. */
struct FSpacePatronTake
{
	static bool Is(const int32 Id) { return (Id >= 764 && Id <= 767) || IsStool(Id) || IsFollowed(Id) || Id == 827; }
	/** One person, close up: up the row to a table, down on the stool, round to the table, and away again. */
	static bool IsStool(const int32 Id) { return Id == 770 || Id == 771; }
	/** 783: a waiter on their rounds. 784: people out walking, one after another. */
	static bool IsFollowed(const int32 Id) { return Id == 783 || Id == 784; }
	/** Picks the liveliest corner of its kind and a clear view of it. False where the plan has none. */
	bool Begin(int32 Id, const ASpaceSite& City);
	FVector Floor() const { return Stand; }
	FVector Eye() const { return Lens; }
	FVector Target() const { return Middle; }
	/** True when the camera has found a better place: the player goes there too. */
	bool Step(int32 Id, ASpaceSite& City, ACameraActor& Camera, const FString& ShotDir, double Time, double Duration);
	bool Finish(int32 Id, const FString& ShotDir, FString& Note);

private:
	/** 827: a dock cart in the street being loaded (SpaceCarryYard.h). */
	bool StepCart(ASpaceSite& City, ACameraActor& Camera, double Time);
	int32 CartMoved = 0, CartFrom = -1, CartPeople = 0;
	/** The streets fill in around the player, so this is looked at again until the take begins. */
	bool Aim(const ASpaceSite& City);

	FVector Middle = FVector::ZeroVector, Lens = FVector::ZeroVector, Stand = FVector::ZeroVector;
	FVector MiddleM = FVector::ZeroVector, BackM = FVector::ZeroVector; // (and the side a counter is seen from)
	int32 Waited = 0;
	FString Csv;
	int32 Stills = 0, MostPeople = 0, MostSeated = 0, MostServing = 0, Arrivals = 0;
	double NextRow = 0., WorstSeat = 0., WorstFoot = 0.;
	TSet<uint32> Came, First;
	TMap<uint32, double> Rose; // who got up from a seat, and when
	int32 Bounced = 0;
	/** The stool takes: every frame of the one person, seen from the seat (cm ahead, to the right and up). */
	void Chase(int32 Id, ASpaceSite& City, ACameraActor& Camera, double Time, double Dt);
	FSpaceChaseShot Shot;
	TArray<TWeakObjectPtr<const ASpaceNpc>> Shown;
	double ShownFor = 0., ShownAt = -1.;
	int32 Laps = 0;
	/** 783: the counter and the table in one picture, from the side with the clearest view of both. */
	bool FrameRound(const ASpaceSite& City);
	/** 783, for as long as they are at the table: from across it, with the faces of whoever sits there, the board, and the waiter. */
	static void Cut(const ASpaceSite& City);
	bool FrameTable(const ASpaceSite& City, const ASpaceNpc& Who, const FVector& To, const FVector& Board);
	FVector TableEye = FVector::ZeroVector, TableAim = FVector::ZeroVector;
	double TableHid = 0.; // for how long somebody has stood before the lens there
	int32 TableLap = 0, TableShots = 0, GuestsSeen = 0;
	bool bAtTable = false;
	/** 783, every frame: is the tray level, is it in the hands, is what stands on the table on the table, do they walk through a chair? */
	void Measure(const ASpaceSite& City, const ASpaceNpc& Who, double Time);
	bool bFramed = false, bStarted = false;
	FString Tray;
	double MostTilt = 0., MostOff = 0., WorstGap = 0.;
	int32 Bumps = 0, Carried = 0, SetDowns = 0;
	FString Bumped, Refusals;
	int32 MostLooking = 0, MostTalking = 0, MostTogether = 0;
	double NextTry = 0., LastTime = -1., MovedAt = -10.;
	/** Twice a second: can the one it is about be seen at all, their head and at least one hand, in the picture and with nothing before them? */
	void Look(const ACameraActor& Camera, double Time);
	TWeakObjectPtr<const ASpaceNpc> Model;
	double NextLook = 0.;
	int32 Looks = 0, Heads = 0, Hands = 0;
	int32 DrawnLooks = 0, DrawnHeads = 0;
	bool InSight() const { return Looks >= 6 && Heads >= .8*Looks && Hands >= .6*Looks && DrawnHeads >= .7*DrawnLooks; }
	bool bServed = false, bAtPeople = false, bAtTables = false;
	TSet<uint8> Acts;
	void Follow(const ASpaceSite& City, double Time);
	TWeakObjectPtr<ASpaceNpc> Subject;
	FString Track;
	double SatAt = -1., LeftAt = -1., SeatGap = 0.;
	FVector Seat = FVector::ZeroVector, Face = FVector::ZeroVector;
};
