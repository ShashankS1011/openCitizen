#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "SpaceSite.h"

// Eye-level photographs on four working street addresses and the main market.
// Absolute addresses keep this proof independent of the current placement file.
namespace SpaceShopsSurvey
{
	struct FFront
	{
		int32 Host;
		FVector Origin;
		double Yaw;
		const TCHAR* Run;
		const TCHAR* Shops[4];

		bool Market() const { return Host==50642; }
		FVector At(const ASpaceSite& Site, const FVector& Offset) const
		{
			return Site.ToWorld(Origin+Offset.RotateAngleAxis(Yaw,FVector::UpVector));
		}
	};
	struct FLens
	{
		int32 Index;
		FVector Eye;
		FVector Aim;
		float Fov;
		FVector Stand;
	};
	inline bool IsShot(int32 Id) { return Id>=440 && Id<=447; }

	inline const FLens& View(int32 Id)
	{
		// 1.626 m above the street, gallery or bazaar floor respectively.
		static const FLens Lenses[]={
			{0,{9.333,-13.005,1.766},{1.145,-1.271,3.418},89.f,{11.751,-12.035,.14}},
			{0,{-3.992,-4.408,1.766},{-2.922,1.355,2.041},79.f,{-2.481,-5.692,.14}},
			{1,{-6.582,1.412,1.846},{-1.967,2.412,2.252},87.f,{-9.618,1.622,.22}},
			{1,{2.183,1.264,1.846},{3.031,2.781,2.081},89.f,{-.229,1.57,.22}},
			{2,{.512,1.358,1.846},{3.442,2.457,1.906},81.f,{-1.552,1.597,.22}},
			{3,{4.748,-5.638,1.766},{-.196,.144,2.07},75.f,{6.812,-5.991,.14}},
			{4,{-4.662,-3.271,1.626},{-8.69,.16,2.039},71.f,{-3.668,-4.486,.0}},
			{4,{-4.738,-2.061,1.626},{.248,.543,1.687},83.f,{-4.29,-3.537,.0}}
		};
		check(IsShot(Id));
		return Lenses[Id-440];
	}

	inline const FFront& Address(const FLens& Lens)
	{
		static const FFront Fronts[]={
			{6021,{-506.58,1401.38,48.},260.52,TEXT("ribbon"),{TEXT("optic"),TEXT("sound"),TEXT("bread"),TEXT("leaf")}},
			{6022,{-538.46,1406.18,48.},266.01,TEXT("petal"),{TEXT("folio"),TEXT("kiln"),TEXT("orbit"),TEXT("harp")}},
			{5222,{-1713.59,1195.39,34.},270.,TEXT("wicker"),{TEXT("lamp"),TEXT("loom"),TEXT("tea"),TEXT("clock")}},
			{8875,{2331.98,1401.29,49.5},11.9,TEXT("switch"),{TEXT("gauge"),TEXT("radio"),TEXT("kite"),TEXT("sugar")}},
			{50642,{138.193,211.3,6.476},186.16,TEXT("hall_spice"),{}}
		};
		return Fronts[Lens.Index];
	}

	using FBatch=UHierarchicalInstancedStaticMeshComponent;

	inline int32 AtPose(const ASpaceSite& Site, const FFront& Front, const FBatch* Batch, const FVector& Local)
	{
		const FVector Origin=Front.At(Site,Local);
		const FVector Axis=(Front.At(Site,Local+FVector::ForwardVector)-Origin).GetSafeNormal();
		int32 Matches=0;
		for (int32 I=0; I<Batch->GetInstanceCount(); ++I)
		{
			FTransform Pose;
			if (Batch->GetInstanceTransform(I,Pose,true) && !Pose.ContainsNaN()
				&& FVector::Dist(Pose.GetLocation(),Origin)<1.5 && Pose.GetScale3D().Equals(FVector::OneVector,.001)
				&& FVector::DotProduct(Axis,Pose.GetRotation().GetForwardVector())>.99999) { ++Matches; }
		}
		return Matches;
	}

	inline bool Installed(const ASpaceSite& Site, const FFront& Front)
	{
		if (Site.SiteName()!=TEXT("meridian_next_v2") || !Site.IsModularV2()) { return false; }
		const FString Expected=FString(TEXT("SM_ms01_"))+Front.Run;
		TArray<FBatch*> Pieces;
		Site.GetComponents<FBatch>(Pieces);
		for (const FBatch* Batch : Pieces)
		{
			if (IsValid(Batch) && Batch->GetStaticMesh() && Batch->GetStaticMesh()->GetName()==Expected
				&& AtPose(Site,Front,Batch,FVector(0.,0.,Front.Market() ? 0. : .22))==1) { return true; }
		}
		return false;
	}

	inline bool Architecture(const ASpaceSite& Site, const FFront& Front, bool bRequireWater, FString& Note)
	{
		TArray<FBatch*> Pieces;
		Site.GetComponents<FBatch>(Pieces);
		const FString Run=FString(TEXT("SM_ms01_"))+Front.Run;
		int32 Hosts=0, Shutters=0, Fitted=0, Instances=0, Failures=0, Slots=0, Optics=0;
		int32 StockFinishes=0;
		TSet<FString> Kinds;
		for (const FBatch* Batch : Pieces)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh=Batch->GetStaticMesh();
			const FString Name=Mesh->GetName();
			const int32 Count=Batch->GetInstanceCount();
			if (Name==TEXT("SM_urb_shopfront_arcade_24m") && Count>0) { ++Failures; }
			if (Front.Market() && Name==TEXT("SM_cdi2_interior_covered_market_bazaar_24m"))
			{
				Fitted+=AtPose(Site,Front,Batch,FVector::ZeroVector);
			}
			if (!Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/MeridianShops/"))) { continue; }
			Kinds.Add(Name);
			const bool bHost=Name==TEXT("SM_ms01_arcade");
			const bool bStock=Name.StartsWith(TEXT("SM_ms01_case_"));
			const bool bBlade=Name.StartsWith(TEXT("SM_ms01_blade_"));
			const bool bPool=Name.StartsWith(TEXT("SM_ms01_pool"));
			const bool bMarket=bPool || Name.StartsWith(TEXT("SM_ms01_hall_")) || Name==TEXT("SM_ms01_basin");
			if (bHost) { Hosts+=Count; }
			if (Name==TEXT("SM_ms01_shut")) { Shutters+=Count; }
			Instances+=Count;
			if (!Batch->IsRegistered() || !Batch->IsVisible() || Count<=0 || Batch->GetNumMaterials()<=0 ||
				(Batch->GetCollisionEnabled()==ECollisionEnabled::NoCollision)!=(bBlade || bStock || bMarket))
			{
				++Failures;
			}
			for (int32 I=0; I<Batch->GetNumMaterials(); ++I)
			{
				const auto* Mat=Batch->GetMaterial(I);
				if (!Mat || Mat->GetName()==TEXT("WorldGridMaterial")) { ++Failures; continue; }
				if (bPool && Mat->GetName().StartsWith(Name.EndsWith(TEXT("_glass")) ? TEXT("M_Fall_") : TEXT("M_Basin_")))
				{
					++Optics;
				}
				if (bStock && Mat->GetName().StartsWith(TEXT("MI_Craft_"))) { ++StockFinishes; }
				++Slots;
			}
			if (Front.Market())
			{
				if (bPool || Name==Run || Name==TEXT("SM_ms01_basin")) { Fitted+=AtPose(Site,Front,Batch,FVector::ZeroVector); }
			}
			else if (bHost || Name==Run)
			{
				Fitted+=AtPose(Site,Front,Batch,FVector(0.,0.,bHost ? .0 : .22));
			}
			else if (bStock || bBlade)
			{
				for (int32 J=0; J<4; ++J)
				{
					if (bStock && Name==FString(TEXT("SM_ms01_case_"))+Front.Shops[J])
					{
						Fitted+=AtPose(Site,Front,Batch,FVector(5.8*J-8.7,0.,.22));
					}
					if (bBlade && (J==1 || J==2) && Name==FString(TEXT("SM_ms01_blade_"))+Front.Shops[J])
					{
						Fitted+=AtPose(Site,Front,Batch,FVector(J==1 ? -5.8 : 5.8,-1.95,5.55));
					}
				}
			}
		}
		Note+=FString::Printf(TEXT(" kinds=%d instances=%d hosts=%d shutters=%d slots=%d fitted=%d water=%d bad=%d"),
			Kinds.Num(),Instances,Hosts,Shutters,Slots,Fitted,Optics,Failures);
		Note+=FString::Printf(TEXT(" case_surfaces=%d"),StockFinishes);
		const bool bCraft=FParse::Param(FCommandLine::Get(),TEXT("CraftFinishes"));
		return (bCraft ? StockFinishes>=90 : StockFinishes==0) && Kinds.Num()==45 && Instances==8144 && Hosts==1001 && Shutters==22 && Slots>=533 &&
			Fitted==(Front.Market() ? 5 : 8) && (!bRequireWater || Optics==2) && Failures==0;
	}

	inline bool Clearance(const ASpaceSite& Site, const FFront& Front, const FLens& Lens, const AActor* Player, FString& Note)
	{
		UWorld* World=Site.GetWorld();
		if (!World || !Player) { return false; }
		FCollisionQueryParams Query(SCENE_QUERY_STAT(MeridianShopsSurvey),false,Player);
		for (TActorIterator<ASpaceNpc> Person(World); Person; ++Person) { Query.AddIgnoredActor(*Person); }
		const FVector Eye=Front.At(Site,Lens.Eye);
		const FVector End=Eye-Site.GetActorUpVector()*206.;
		FHitResult Support;
		const bool bFloor=World->LineTraceSingleByChannel(Support,Eye,End,ECC_Pawn,Query);
		const double Height=bFloor ? FVector::Dist(Eye,Support.ImpactPoint) : -1.;
		const double Stand=FVector::Dist(Player->GetActorLocation(),Front.At(Site,Lens.Stand));
		Note+=FString::Printf(TEXT(" eye_cm=%.2f stand_cm=%.2f"),Height,Stand);
		// The shop survey starts on the street, crosses both cut openings
		// and follows the aisle to both ends. Leave 12 cm for the curb.
		TArray<FVector> Path;
		if (!Front.Market())
		{
			Path={{-2.9,-5.65,1.22},{-2.9,1.576,1.22},{-9.913,1.576,1.22},{9.913,1.576,1.22},
				{2.9,1.576,1.22},{2.9,-5.65,1.22}};
		}
		else
		{
			Path={{0.,-9.595,1.},{0.,-4.473,1.},{-2.217,-3.812,1.},{-4.422,-3.941,1.},
				{-4.342,3.718,1.},{0.,4.072,1.},{4.345,3.66,1.},{4.452,.13,1.}};
		}
		double Length=0.;
		for (int32 I=1; I<Path.Num(); ++I)
		{
			const FVector A=Front.At(Site,Path[I-1]), B=Front.At(Site,Path[I]);
			FHitResult Hit;
			if (World->SweepSingleByChannel(Hit,A,B,Site.GetActorQuat(),ECC_Pawn,FCollisionShape::MakeCapsule(34.f,88.f),Query))
			{
				Note+=FString::Printf(TEXT(" block=%d hit=%s cm=%.2f"),I,*GetNameSafe(Hit.GetComponent()),Hit.Distance);
				return false;
			}
			Length+=FVector::Dist(A,B)*.01;
		}
		Note+=FString::Printf(TEXT(" route_m=%.2f sweeps=%d"),Length,Path.Num()-1);
		return bFloor && FMath::Abs(Height-162.6)<5. && Stand>76. && Stand<111.;
	}

	inline bool Verify(const ASpaceSite& Site, const AActor* Player, int32 Id, const FVector& Eye,
		const FVector& Forward, float Fov, FString& Note)
	{
		const auto& Lens=View(Id);
		const auto& Front=Address(Lens);
		const FVector From=Front.At(Site,Lens.Eye);
		const FVector Direction=(Front.At(Site,Lens.Aim)-From).GetSafeNormal();
		const double Drift=FVector::Dist(From,Eye);
		const bool bLens=Drift<2. && FVector::DotProduct(Forward,Direction)>.99999 && FMath::Abs(Fov-Lens.Fov)<.05f;
		const bool bArt=Architecture(Site,Front,Id==447,Note);
		const bool bRoute=Clearance(Site,Front,Lens,Player,Note);
		const bool bPass=bLens && bArt && bRoute;
		Note+=FString::Printf(TEXT(" shop_survey=%d host=%d lens=%d art=%d path=%d drift_cm=%.3f"),
			bPass,Front.Host,bLens,bArt,bRoute,Drift);
		return bPass;
	}
}
