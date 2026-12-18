#include "SpaceQuarterSurvey.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceQuarterLights.h"
#include "SpaceSite.h"

namespace SpaceQuarterSurvey
{
	using namespace SpacePlaceLayer;

	static const FDoc& Read()
	{
		// Load only during QA, including for matched control shots.
		static const FDoc Data = []()
		{
			FDoc Document;
			FString Text;
			const FString Path = FPaths::ProjectContentDir() / TEXT("Places/meridian_next_quarters_v1.json");
			if (FFileHelper::LoadFileToString(Text, *Path))
			{
				FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Document);
			}
			return Document;
		}();
		return Data;
	}

	bool Moving()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("QuarterTravel"));
	}

	static FVector XYZ(const FRows& Row, int32 Start)
	{
		return FVector(Row[Start]->AsNumber(), Row[Start+1]->AsNumber(), Row[Start+2]->AsNumber());
	}

	static bool IsWalk(int32 Id) { return (Id >= 549 && Id <= 551) || (Id >= 561 && Id <= 563); }
	static constexpr double WalkSeconds = 20.;

	// The path also goes to the group 12 capsule sweeps. Stay exactly above
	// that centreline, including on small landings between flights. Only the
	// gaze anticipates a bend, so the camera never cuts through a shop jamb.
	struct FSurveyWalk
	{
		struct FLeg
		{
			FVector Start;
			FVector End;
			double At;
			double Length;
			FRotator Heading;
		};

		TArray<FLeg> Legs;
		double Metres = 0.;

		bool Append(const FVector& A, const FVector& B)
		{
			const FVector Delta = B-A;
			const double Span = Delta.Size();
			if (!FMath::IsFinite(Span) || Delta.Size2D() < .001) { return false; }
			Legs.Add(FLeg{A,B,Metres,Span,Delta.Rotation()});
			Metres += Span;
			return FMath::IsFinite(Metres);
		}

		void Pose(double Seconds, FView& Lens) const
		{
			// Integrate constant speed in 3D with a short lead-in and stop.
			// Arc length, gaze and timing are independent of frame rate.
			constexpr double Ease = .4;
			const double T = FMath::Clamp(Seconds,0.,WalkSeconds);
			const double Phase = T < Ease ? FMath::Square(T)/(2.*Ease) :
				T > WalkSeconds-Ease ? WalkSeconds-Ease-FMath::Square(WalkSeconds-T)/(2.*Ease) : T-.5*Ease;
			const double S = Metres * (Phase/(WalkSeconds-Ease));
			Lens.TravelMetres = S;
			Lens.PathMetres = Metres;
			const FLeg* Current = &Legs[0];
			double Yaw = Current->Heading.Yaw;
			double Pitch = Current->Heading.Pitch;
			for (int32 I=1; I<Legs.Num(); ++I)
			{
				const FLeg& Next = Legs[I];
				const FRotator& Before = Legs[I-1].Heading;
				if (Next.At <= S) { Current = &Next; }
				// Turn over a few paces. Blend angles through north and keep
				// the horizon stable as a flight meets a flat landing.
				const double ToCorner = S-Next.At;
				Yaw += FMath::FindDeltaAngleDegrees(Before.Yaw,Next.Heading.Yaw)
					* FMath::SmoothStep(-1.7,1.1,ToCorner);
				Pitch += (Next.Heading.Pitch-Before.Pitch)*FMath::SmoothStep(-2.,1.3,ToCorner);
			}
			const double Alpha = FMath::Clamp((S-Current->At)/Current->Length,0.,1.);
			const FVector Floor = FMath::Lerp(Current->Start,Current->End,Alpha);
			Lens.Ground = Floor.Z;
			Lens.Eye = Floor+FVector(0.,0.,1.64);
			Lens.Target = Lens.Eye+FRotator(FMath::Clamp(.57*Pitch-2.,-22.,18.),Yaw,0.).Vector()*6.;
		}
	};

	static const FSurveyWalk* WalkFor(int32 Id)
	{
		// [shot, duration, x0,y0,z0, ...] in site metres at floor level.
		// Fail closed on incomplete data, without affecting older surveys.
		static const TMap<int32,FSurveyWalk> Walks = []() -> TMap<int32,FSurveyWalk>
		{
			const FDoc& Report = Read();
			const FRows* Items = nullptr;
			if (!Report || !Report->TryGetArrayField(TEXT("survey_walks"),Items) || (Items->Num()!=3 && Items->Num()!=6)) { return {}; }
			TMap<int32,FSurveyWalk> Result;
			for (const auto& Item : *Items)
			{
				const FRows* Row = nullptr;
				int32 Shot = INDEX_NONE;
				if (!Item || !Item->TryGetArray(Row) || Row->Num()<8 || (Row->Num()-2)%3 || !Numbers(Row,Row->Num())
					|| !(*Row)[0]->TryGetNumber(Shot) || !IsWalk(Shot) || (*Row)[0]->AsNumber()!=Shot
					|| (*Row)[1]->AsNumber()!=WalkSeconds || Result.Contains(Shot)) { return {}; }
				FSurveyWalk& Path = Result.Add(Shot);
				for (int32 J=5; J<Row->Num(); J+=3)
				{
					if (!Path.Append(XYZ(*Row,J-3),XYZ(*Row,J))) { return {}; }
				}
			}
			return Result;
		}();
		return Walks.Find(Id);
	}

	FView View(int32 Id, double Seconds)
	{
		const FDoc& Report = Read();
		const FRows* Views = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("survey"), Views)) { return {}; }
		for (const auto& Item : *Views)
		{
			const FRows* Row = nullptr;
			if (!Item->TryGetArray(Row) || !Numbers(Row,16) || (*Row)[0]->AsNumber() != Id) { continue; }
			FView Result;
			Result.Block = static_cast<int32>((*Row)[1]->AsNumber());
			Result.Eye = XYZ(*Row, 2);
			Result.Target = XYZ(*Row, 5);
			Result.Fov = static_cast<float>((*Row)[14]->AsNumber());
			Result.Ground = (*Row)[15]->AsNumber();
			if ((Id >= 540 && Id < 552 && Result.Block!=113) || (Id >= 552 && Result.Block!=701)) { return {}; }
			if (IsWalk(Id))
			{
				const FSurveyWalk* Path = WalkFor(Id);
				if (!Path) { return {}; }
				if (Moving()) { Path->Pose(Seconds,Result); }
			}
			else if (Moving() && Id < 540)
			{
				constexpr double Ease = .31;
				constexpr double Length = 3.85;
				const double T = FMath::Clamp(Seconds,-Ease,Length+Ease);
				const double Edge = T < 0. ? FMath::Square(T) : T > Length ? -FMath::Square(T-Length) : 0.;
				const double Weight = (T+Edge/(2.*Ease))/Length;
				Result.Eye += XYZ(*Row, 8)*Weight;
				Result.Target += XYZ(*Row, 11)*Weight;
			}
			return Result;
		}
		return {};
	}

	// Vertical offset of a sphere tangent to the walkable surface. Adjacent
	// sweeps must share a centre at a grade break. With an independent lift
	// per segment a flat landing would end 6 cm below the start of a ramp.
	static double ContactLift(const FVector& A, const FVector& B)
	{
		const double Grade = FMath::Clamp(FMath::Abs(B.Z-A.Z) / FMath::Max(.01,(B-A).Size2D()), 0., 1.);
		return 34. * (FMath::Sqrt(1.+Grade*Grade)-1.);
	}

	static bool Paths(const ASpaceSite& Site, const FRows& Segments, FString& Note)
	{
		// Sweep against shipping collision, including viaduct props, fixtures,
		// vendors' counters and the existing city. This is deliberately after
		// performance sampling. Only movable characters are filtered out.
		const FVector Up = Site.GetActorUpVector();
		UWorld* World = Site.GetWorld();
		FCollisionQueryParams Query(SCENE_QUERY_STAT(MeridianPassages),false);
		for (TActorIterator<APawn> Pawns(World); Pawns; ++Pawns) { Query.AddIgnoredActor(*Pawns); }
		for (TActorIterator<ASpaceNpc> Npcs(World); Npcs; ++Npcs) { Query.AddIgnoredActor(*Npcs); }
		int32 Routes = 0, Stopped = 0, Steps = 0, Unsupported = 0, Unknown = 0;
		int32 Select = 0;
		FParse::Value(FCommandLine::Get(),TEXT("QuarterGroup="),Select);
		int32 Filter = -1;
		FParse::Value(FCommandLine::Get(),TEXT("QuarterBlock="),Filter);
		TMap<int32,FString> Counters;
		const FRows* Stops = nullptr;
		if (Read()->TryGetArrayField(TEXT("counters"),Stops))
		{
			for (const auto& V : *Stops)
			{
				const FRows* Entry = nullptr;
				int32 Index = -1;
				FString Name;
				if (!V->TryGetArray(Entry) || Entry->Num()!=2 || !(*Entry)[0]->TryGetNumber(Index) ||
					!(*Entry)[1]->TryGetString(Name) ||
					(!Name.StartsWith(TEXT("nl41_")) && !Name.StartsWith(TEXT("tn50_"))) ||
					!Segments.IsValidIndex(Index) || Counters.Contains(Index)) { return false; }
				Counters.Add(Index,FString(TEXT("SM_"))+Name);
			}
		}
		auto HitName = [](const FHitResult& H)
		{
			const auto* Shapes = Cast<UStaticMeshComponent>(H.GetComponent());
			return Shapes && Shapes->GetStaticMesh() ? Shapes->GetStaticMesh()->GetName() : GetNameSafe(H.GetComponent());
		};
		TMap<FString,int32> Collisions;
		int32 Hands=0, OutOfReach=0;
		for (int32 Walk=0; Walk<Segments.Num(); ++Walk)
		{
			const auto& Value = Segments[Walk];
			const FRows* Row = nullptr;
			if (!Value->TryGetArray(Row) || Row->Num() < 8 || (Row->Num()-2)%3 || !Numbers(Row,Row->Num())) { return false; }
			const int32 Block = static_cast<int32>((*Row)[0]->AsNumber());
			const int32 Group = static_cast<int32>((*Row)[1]->AsNumber());
			if ((Select && Select!=Group) || (Filter >= 0 && Block!=Filter)) { continue; }
			++Routes;
			FVector Last = XYZ(*Row,2);
			double PreviousLift = 0.;
			for (int32 J = 5; J < Row->Num(); J += 3)
			{
				const FVector Next = XYZ(*Row,J);
				const FVector A = Site.ToWorld(Last), B = Site.ToWorld(Next);
				const int32 Parts = FMath::Max(1,FMath::CeilToInt(FVector::Dist(A,B)/90.));
				FHitResult Hit;
				for (int32 K = J == 5 ? 0 : 1; K <= Parts; ++K)
				{
					const FVector Base = FMath::Lerp(A,B,double(K)/Parts);
					++Steps;
					const bool Found = World->LineTraceSingleByChannel(Hit,Base+Up*42.,Base-Up*61.,ECC_Pawn,Query);
					const double Gap = Found ? ((Hit.ImpactPoint-Base) | Up) : -100.;
					if (!Found || Gap < -14. || Gap > 16.)
					{
						if (++Unsupported <= 18)
						{
							UE_LOG(LogTemp, Warning, TEXT("[quarters-foot] lost block=%d group=%d walk=%d section=%d at=%s gap=%.1f object=%s"),
								Block,Group,Routes,J,*FMath::Lerp(Last,Next,double(K)/Parts).ToString(),Gap,*HitName(Hit));
						}
					}
				}
				// Keep the 34 cm radius, 1.76 m height, 6 cm foot margin
				// and floor probes unchanged. Both ends of each sweep use
				// the steeper of the two surfaces incident at that vertex.
				const double Lift = ContactLift(Last,Next);
				const double Ahead = J+3 < Row->Num() ? ContactLift(Next, XYZ(*Row,J+3)) : 0.;
				const FVector Start = A + Up * (94.+FMath::Max(PreviousLift,Lift));
				FVector Finish = B + Up * (94.+FMath::Max(Lift,Ahead));
				if (const auto* Counter = Counters.Find(Walk); Counter && J+3==Row->Num())
				{
					// The service line is an open floor limit. Leave 2 cm
					// between the front of the capsule and that limit. Prove
					// the worker can serve the player through this opening.
					if ((Group!=4 && Group!=5) || Lift>0. || FVector::Dist(A,B)<96.) { return false; }
					const FVector Approach = (B-A).GetSafeNormal();
					Finish -= Approach*36.;
					const FVector Reach = B - Approach*36. + Up*70.;
					++Hands;
					const bool bContact = World->LineTraceSingleByChannel(Hit,Reach,Reach+Approach*76.,ECC_Pawn,Query);
					if (!bContact || HitName(Hit)!=*Counter || Hit.Distance<34.)
					{
						if (++OutOfReach<=12)
						{
							UE_LOG(LogTemp, Warning, TEXT("[quarters-foot] service block=%d route=%d expected=%s found=%s range=%.1f"),
								Block,Walk,**Counter,*HitName(Hit),Hit.Distance);
						}
					}
				}
				PreviousLift = Lift;
				if (FVector::DistSquared(A,B)<.01) { ++Unknown; }
				else if (World->SweepSingleByChannel(Hit,Start,Finish,Site.GetActorQuat(),
						ECC_Pawn,FCollisionShape::MakeCapsule(34.f,88.f),Query))
				{
					const FString MeshName = HitName(Hit);
					const int32 Occurrences = ++Collisions.FindOrAdd(MeshName);
					++Stopped;
					if (Occurrences <= 5 || Stopped<=12)
					{
						UE_LOG(LogTemp, Warning, TEXT("[quarters-foot] stop block=%d group=%d walk=%d section=%d from=%s to=%s s=%.3f mesh=%s"),
							Block,Group,Routes,J,*Last.ToString(),*Next.ToString(),Hit.Time,
							*MeshName);
					}
				}
				Last=Next;
			}
		}
		for (const auto& Pair : Collisions)
		{
			UE_LOG(LogTemp, Display, TEXT("[quarters-foot] obstacle mesh=%s count=%d"),*Pair.Key,Pair.Value);
		}
		Note += FString::Printf(TEXT(" counters=%d unreachable=%d"),Hands,OutOfReach);
		Note += FString::Printf(TEXT(" route_count=%d sweeps_blocked=%d floor_samples=%d steps_lost=%d zero_steps=%d"),
			Routes, Stopped, Steps, Unsupported, Unknown);
		return Routes > 0 && !Stopped && !Unsupported && !Unknown && !OutOfReach;
	}

	// Only count families owned by this layer. The foliage and original city
	// kits are also installed outside it, including in the control scene.
	static bool QuarterFamily(const FStringView Key)
	{
		static constexpr const TCHAR* Prefixes[] = {
			TEXT("cc41_"), TEXT("nl41_"), TEXT("mp42_"), TEXT("pc42_"), TEXT("sc42_"),
			TEXT("mb43_"), TEXT("mr45_"), TEXT("fr46_"), TEXT("ex44_"), TEXT("mp45_"),
			TEXT("mk47_"), TEXT("cr48_"), TEXT("fe48_"), TEXT("ub49_"), TEXT("tn50_")
		};
		for (const TCHAR* Prefix : Prefixes)
		{
			if (Key.StartsWith(Prefix)) { return true; }
		}
		return false;
	}

	bool Verify(const ASpaceSite& Site, int32 Id, double Seconds, const FVector& Eye,
		const FVector& Forward, float Fov, bool bRequested, FString& Note)
	{
		const FView Lens = View(Id, Seconds);
		const FDoc& Report = Read();
		const FRows *Limits = nullptr, *Route = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("cuts"),Limits) || !Numbers(Limits,3) ||
			!Report->TryGetArrayField(TEXT("walks"),Route) || Lens.Block < 0) { return false; }
		int32 Level = bRequested ? 3 : 0;
		if (bRequested) { FParse::Value(FCommandLine::Get(),TEXT("MeridianQuarterLevel="),Level); }
		Level = FMath::Clamp(Level,0,3);
		const FVector Expected = Site.ToWorld(Lens.Eye);
		const FVector Aim = (Site.ToWorld(Lens.Target)-Expected).GetSafeNormal();
		const double Drift = FVector::Dist(Eye,Expected);
		const bool Aimed = Drift < 2. && (Forward | Aim) > .99999 && FMath::Abs(Fov-Lens.Fov) < .05f;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Groups;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Groups);
		int32 Units = 0, Nulls = 0, Lit = 0, Missing = 0;
		TMap<FString,int32> Count;
		for (const auto* G : Groups)
		{
			if (!IsValid(G) || !G->GetStaticMesh()) { continue; }
			const FString Name = G->GetStaticMesh()->GetName();
			if (!Name.StartsWith(TEXT("SM_")) || !QuarterFamily(FStringView(Name).RightChop(3))) { continue; }
			Count.FindOrAdd(Name) += G->GetInstanceCount();
			Units += G->GetInstanceCount();
			for (int32 I=0; I<G->GetNumMaterials(); ++I) { Nulls += !G->GetMaterial(I); }
			Lit += int32(G->CastShadow);
		}
		int32 Added[3] = {};
		if (Level)
		{
			// Cuts are cumulative. Account for each layer separately, then
			// compare every mesh name even if the aggregate total matches.
			const FRows *IDs = nullptr, *Instances = nullptr;
			if (!Report->TryGetArrayField(TEXT("block_part_ids"),IDs) ||
				!Report->TryGetArrayField(TEXT("instances"),Instances)) { return false; }
			int32 Begin = 0;
			for (int32 Layer=0; Layer<3; ++Layer)
			{
				int32 End = 0;
				if (!(*Limits)[Layer]->TryGetNumber(End) || (*Limits)[Layer]->AsNumber()!=End ||
					End<Begin || End>Instances->Num()) { return false; }
				for (int32 I=Begin; Layer<Level && I<End; ++I)
				{
					const FRows* Instance = nullptr;
					int32 Index = INDEX_NONE;
					FString Key;
					if (!(*Instances)[I]->TryGetArray(Instance) || !Numbers(Instance,6) ||
						!(*Instance)[0]->TryGetNumber(Index) || (*Instance)[0]->AsNumber()!=Index ||
						!IDs->IsValidIndex(Index) || !(*IDs)[Index]->TryGetString(Key)) { return false; }
					if (!QuarterFamily(FStringView(Key))) { continue; }
					++Added[Layer];
					--Count.FindOrAdd(FString(TEXT("SM_"))+Key);
				}
				Begin = End;
			}
			if (Begin!=Instances->Num()) { return false; }
		}
		for (const auto& Pair : Count) { Missing += FMath::Abs(Pair.Value); }
		const auto* Pool = Site.PassageLights();
		const bool bCheckRoutes = FParse::Param(FCommandLine::Get(), TEXT("QuarterSweep")) && Level == 3;
		const bool bPaths = !bCheckRoutes || Paths(Site,*Route,Note);
		const bool bWalking = IsWalk(Id) && Moving();
		const bool bArrived = !bWalking || (Seconds>=WalkSeconds && Lens.PathMetres>0. &&
			FMath::IsNearlyEqual(Lens.TravelMetres,Lens.PathMetres,.001));
		const bool bGood = Aimed && bPaths && bArrived && Site.IsModularV2() && Missing == 0 && !Nulls &&
			(Level ? Units > 0 && Lit > 0 : Units == 0) && (!Pool || Pool->Active()<=Pool->Capacity());
		Note += FString::Printf(TEXT(" quarter_ok=%d level=%d plot=%d units=%d groups=%d mismatch=%d nulls=%d lights=%d/%d pool=%d travel=%d drift_cm=%.3f"),
			bGood,Level,Lens.Block,Units,Count.Num(),Missing,Nulls,Pool?Pool->Active():0,Pool?Pool->Fixtures():0,
			Pool?Pool->Capacity():0,Moving(),Drift);
		Note += FString::Printf(TEXT(" layer_units=%d/%d/%d"),Added[0],Added[1],Added[2]);
		if (bWalking)
		{
			Note += FString::Printf(TEXT(" walked_m=%.3f path_m=%.3f arrived=%d"),
				Lens.TravelMetres,Lens.PathMetres,bArrived);
		}
		return bGood;
	}
}
