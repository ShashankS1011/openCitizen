#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "SpaceMeridianHomes.h"
#include "SpaceSmartObjectRegistry.h"

// On-site photographs. Keep the player on the tested path just behind the
// camera or around the corner. The normal proximity sensor opens each door.
namespace SpaceHomesSurvey
{
	struct FLens
	{
		const TCHAR* Address;
		const TCHAR* Frame;
		FVector Eye;
		FVector Aim;
		float Fov;
		FVector Stand;
		int32 Door;
	};
	inline bool IsShot(int32 Id) { return Id>=420 && Id<=425; }

	inline const FLens& View(int32 Id)
	{
		// Each lens is 1.626 m above a measured contact on this specific kit.
		static const FLens Lenses[]={
			{TEXT("mn_00047"),TEXT("step"),{1.776,-9.951,1.646},{3.466,-5.43,1.657},86.f,{0.,-11.355,.020},0},
			{TEXT("mn_00047"),TEXT("step"),{-3.663,7.621,1.705},{-1.789,10.863,1.369},91.f,{-3.41,4.873,.079},2},
			{TEXT("mn_00118"),TEXT("block"),{8.562,.681,1.705},{-3.821,1.459,1.427},90.f,{11.49,2.868,.079},4},
			{TEXT("mn_00118"),TEXT("block"),{-1.957,.635,1.705},{-4.139,-4.468,1.478},82.f,{-3.41,2.85,.079},2},
			{TEXT("mn_00121"),TEXT("deco"),{2.739,-5.012,1.705},{3.041,3.46,1.449},84.f,{1.337,-8.109,.031},0},
			{TEXT("mn_00121"),TEXT("deco"),{3.855,10.544,1.705},{2.283,6.171,1.507},95.f,{4.689,3.69,.079},2}
		};
		check(IsShot(Id));
		return Lenses[Id-420];
	}

	inline const FSpaceCityBuildingInterior* Address(const ASpaceSite& Site, const FLens& Lens)
	{
		if (!Site.IsModularV2() || Site.SiteName()!=TEXT("meridian_next_v2") || !Site.HasCityInteriorManifest())
		{
			return nullptr;
		}
		const auto* B=Site.CityInteriors().FindBuildingById(Lens.Address);
		return B && FSpaceMeridianHomes::Fitted(*B) && B->InteriorDoors.Num()>=Lens.Door ? B : nullptr;
	}

	inline FVector At(const ASpaceSite& Site, const FSpaceCityBuildingInterior& B, const FVector& Point)
	{
		return Site.ToWorld(B.BuildingLocalToSiteM(Point));
	}

	// A seat is usable only if the actual registered chair and its player
	// interaction agree in the rotated site frame. Distinguish a missing
	// component, a different mesh, a shifted pivot and a missing slot.
	inline int32 CheckSeats(const ASpaceSite& Site, const FSpaceCityBuildingInterior& B,
		const TArray<UStaticMeshComponent*>& Pieces, FString& Note)
	{
		const int32 Unit=Site.CityInteriors().Buildings.IndexOfByPredicate(
			[&](const auto& Entry){ return Entry.BuildingId==B.BuildingId; });
		const auto& Registry=Site.SmartObjects();
		TArray<int32> Keys;
		Registry.GetBuildingSlotIds(FName(*Site.SiteName()),Unit,Keys);
		TSet<const UStaticMeshComponent*> Mapped;
		TSet<int32> Matched;
		int32 Expected=0;
		double MaxShift=0., MaxHip=0.;
		static const FString Chair=TEXT("mkhs_designer_accent_armchair_1m");
		for (const auto& Seat : B.Props)
		{
			if (Seat.PartId!=Chair) { continue; }
			++Expected;
			const FVector Goal=Site.ToWorld(Seat.WorldPosM);
			const UStaticMeshComponent* Best=nullptr;
			double Gap=DBL_MAX;
			for (const UStaticMeshComponent* Piece : Pieces)
			{
				if (!IsValid(Piece) || !Piece->IsRegistered() || !Piece->IsVisible() ||
					!Piece->GetStaticMesh() || Piece->IsA<UInstancedStaticMeshComponent>()) { continue; }
				const double D=FVector::Dist(Piece->GetComponentLocation(),Goal);
				if (D<Gap) { Gap=D; Best=Piece; }
			}
			const bool bChair=Best && Best->GetStaticMesh()->GetFName()==TEXT("SM_mkhs_designer_accent_armchair_1m");
			if (!bChair || Gap>=2.)
			{
				UE_LOG(LogTemp,Display,TEXT("[home-seat] %s #%d gap_cm=%.2f nearest=%s delta=%s minZ=%.2f"),
					*B.BuildingId,Expected,Best?Gap:-1.,Best?*Best->GetStaticMesh()->GetPathName():TEXT("none"),
					Best?*(Best->GetComponentLocation()-Goal).ToString():TEXT("none"),
					Best?Best->GetStaticMesh()->GetBounds().GetBox().Min.Z:0.);
				continue;
			}
			MaxShift=FMath::Max(MaxShift,Gap);
			Mapped.Add(Best);
			const FVector Hip=Best->GetComponentTransform().TransformPosition(FVector(0.,42.,44.));
			double Error=DBL_MAX;
			int32 Found=INDEX_NONE;
			for (const int32 Key : Keys)
			{
				FSpaceSmartObjectClaim Slot;
				if (!Registry.GetSlotInfo(Key,Slot) || !Slot.bHasSeatHip || !Slot.bAllowPlayer || Slot.PartId!=Chair) { continue; }
				const double D=FVector::Dist(Hip,Slot.SeatHipWorldCm);
				if (D<Error) { Error=D; Found=Key; }
			}
			if (Found!=INDEX_NONE && Error<2.)
			{
				MaxHip=FMath::Max(MaxHip,Error);
				Matched.Add(Found);
			}
			else
			{
				UE_LOG(LogTemp,Display,TEXT("[home-seat] %s #%d slots=%d hip_gap_cm=%.2f"),
					*B.BuildingId,Expected,Keys.Num(),Found==INDEX_NONE?-1.:Error);
			}
		}
		Note+=FString::Printf(TEXT(" chair_mesh=%d/%d seat_points=%d shift_cm=%.3f hip_cm=%.3f"),
			Mapped.Num(),Expected,Matched.Num(),MaxShift,MaxHip);
		return Mapped.Num()==Expected && Matched.Num()==Expected ? Expected : 0;
	}

	inline bool Architecture(const ASpaceSite& Site, const FSpaceCityBuildingInterior& B, const FLens& Lens, FString& Note)
	{
		const FString Folder=TEXT("/Game/Art/Modular/MeridianHomes/");
		const FString Frame=FString(TEXT("SM_mh01_"))+Lens.Frame;
		const FVector Origin=At(Site,B,FVector::ZeroVector);
		TArray<UStaticMeshComponent*> Pieces;
		Site.GetComponents<UStaticMeshComponent>(Pieces);
		int32 Hosts=0, Repaired=0, Placements=0, Slots=0, Bad=0;
		int32 Owner=0, Portal=0, Glass=0;
		const int32 Seats=CheckSeats(Site,B,Pieces,Note);
		for (const UStaticMeshComponent* Piece : Pieces)
		{
			if (!IsValid(Piece) || !Piece->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh=Piece->GetStaticMesh();
			const auto* Batch=Cast<UHierarchicalInstancedStaticMeshComponent>(Piece);
			if (!Batch) { continue; }
			if (!Mesh->GetPathName().StartsWith(Folder)) { continue; }
			const FString Name=Mesh->GetName();
			const bool bHost=Name.StartsWith(TEXT("SM_cdi"));
			const bool bPane=Name.EndsWith(TEXT("_glass"));
			const bool bPlate=Name.StartsWith(TEXT("SM_mh01_number_"));
			const int32 Count=Batch->GetInstanceCount();
			Placements+=Count;
			if (bHost) { Hosts+=Count; }
			if (Name==TEXT("SM_cdi3_interior_walkin_apartment_block_18m")) { Repaired+=Count; }
			if (!Batch->IsRegistered() || !Batch->IsVisible() || !Batch->GetNumMaterials() ||
				(Batch->GetCollisionEnabled()==ECollisionEnabled::NoCollision)!=(bPane || bPlate))
			{
				++Bad;
			}
			for (int32 I=0; I<Batch->GetNumMaterials(); ++I)
			{
				if (!Batch->GetMaterial(I)) { ++Bad; }
				else { ++Slots; }
			}
			if (Name!=Frame && Name!=Frame+TEXT("_glass") && Name!=TEXT("SM_")+B.ShellPartId) { continue; }
			for (int32 I=0; I<Count; ++I)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(I,Pose,true) || Pose.ContainsNaN() ||
					FVector::Dist(Pose.GetLocation(),Origin)>=1. || !Pose.GetScale3D().Equals(FVector::OneVector,.001))
				{
					continue;
				}
				const FVector Axis=At(Site,B,FVector::ForwardVector)-Origin;
				if (FVector::DotProduct(Axis.GetSafeNormal(),Pose.GetRotation().GetForwardVector())<.99999) { ++Bad; }
				if (bHost) { ++Owner; }
				else if (bPane) { ++Glass; }
				else { ++Portal; }
			}
		}
		const bool bPass=Bad==0 && Owner==1 && Portal==1 && Glass==1 && Seats==B.InteriorDoors.Num()
			&& Hosts==591 && Repaired==107 && Placements==6747;
		Note+=FString::Printf(TEXT(" hosts=%d repaired=%d placements=%d slots=%d bad=%d frame=%d/%d/%d seats=%d"),
			Hosts,Repaired,Placements,Slots,Bad,Owner,Portal,Glass,Seats);
		return bPass;
	}

	inline bool Doors(const ASpaceSite& Site, const FSpaceCityBuildingInterior& B, const FLens& Lens, FString& Note)
	{
		int32 Found=0;
		bool bOpen=Lens.Door==0;
		for (int32 Index=0; Index<B.InteriorDoors.Num(); ++Index)
		{
			const auto& Entry=B.InteriorDoors[Index];
			const auto* Door=Site.SlidingDoors().FindByPredicate([&](const auto& Other){return Other.DoorId==Entry.DoorId;});
			if (!Door || !IsValid(Door->LeafA.Get()) || !Door->LeafA->GetStaticMesh() ||
				Door->LeafA->GetStaticMesh()->GetName()!=TEXT("SM_mh01_leaf") ||
				!Door->bUsesTier3DoorMesh || Door->bLocked) { continue; }
			const FVector Origin=ASpaceSite::SiteLocalCm(Entry.WorldPosM,true);
			const FVector Offset=ASpaceSite::SiteLocalCm(
				FVector(-Entry.WorldNormal.Y,Entry.WorldNormal.X,0.)*Entry.SwingSign,true);
			const FVector Expected=Origin+Offset*(.92*Entry.WidthM*Door->VisualAlpha);
			if (FVector::Dist(Origin,Door->OriginLocalCm)>1. || FVector::Dist(Expected,Door->LeafA->GetRelativeLocation())>1.) { continue; }
			++Found;
			if (Index+1==Lens.Door)
			{
				bOpen=Door->OpenAlpha>.98f && !Door->bLeavesBlocking &&
					Door->LeafA->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
			}
		}
		Note+=FString::Printf(TEXT(" leaves=%d/%d gate=%d open_ok=%d"),Found,B.InteriorDoors.Num(),Lens.Door,bOpen);
		return Found==B.InteriorDoors.Num() && bOpen;
	}

	inline TArray<FVector> Route(const FSpaceCityBuildingInterior& B, const FLens& Lens)
	{
		// Body centre 104 cm above the shell datum. Leave just enough
		// space for the original bevels and the 79 mm gallery floor.
		TArray<FVector> Path;
		if (B.BuildingId==TEXT("mn_00047"))
		{
			Path={{0.,-11.355,1.04},{0.,-8.113,1.04},{2.587,-7.448,1.04},{3.48,-6.606,1.04},{3.48,2.975,1.04}};
			if (Lens.Door) { Path.Add(FVector(3.48,3.792,1.04)); }
		}
		else if (B.BuildingId==TEXT("mn_00118"))
		{
			Path={{9.6,-10.55,1.04},{9.6,-8.373,1.04},{9.6,-6.676,1.04},{9.6,1.21,1.04}};
		}
		else
		{
			Path={{1.3,-8.75,1.04},{1.344,-6.826,1.04},{2.699,-5.352,1.04},
				{2.862,-4.179,1.04},{2.862,1.946,1.04},{2.862,3.646,1.04}};
		}
		if (Lens.Door)
		{
			const FVector Point=B.InteriorDoors[Lens.Door-1].LocalPosM;
			Path.Add(FVector(Point.X,Path.Last().Y,1.04));
			Path.Add(FVector(Point.X,Point.Y+1.16,1.04));
		}
		return Path;
	}

	inline bool Clearance(const ASpaceSite& Site, const FSpaceCityBuildingInterior& B, const FLens& Lens,
		const AActor* Player, FString& Note)
	{
		UWorld* World=Site.GetWorld();
		if (!World || !Player) { return false; }
		// Test the cooked solids, including the actual doors and furnishings.
		// Residents can use the route at the same time as the survey.
		FCollisionQueryParams Query(SCENE_QUERY_STAT(MeridianHomesSurvey),false,Player);
		for (TActorIterator<ASpaceNpc> Person(World); Person; ++Person) { Query.AddIgnoredActor(*Person); }
		const FQuat Up=Site.GetActorQuat();
		const FVector Start=At(Site,B,Lens.Eye);
		const FVector End=Start-Site.GetActorUpVector()*202.;
		FHitResult Support;
		const bool bSupported=World->LineTraceSingleByChannel(Support,Start,End,ECC_Pawn,Query);
		const double Height=bSupported ? FVector::Dist(Support.ImpactPoint,Start) : -1.;
		const double Offset=FVector::Dist(Player->GetActorLocation(),At(Site,B,Lens.Stand));
		Note+=FString::Printf(TEXT(" eye_cm=%.2f stand_cm=%.2f"),Height,Offset);
		const auto Path=Route(B,Lens);
		double Length=0.;
		for (int32 I=1; I<Path.Num(); ++I)
		{
			const FVector A=At(Site,B,Path[I-1]), Z=At(Site,B,Path[I]);
			FHitResult Hit;
			if (World->SweepSingleByChannel(Hit,A,Z,Up,ECC_Pawn,FCollisionShape::MakeCapsule(34.f,88.f),Query))
			{
				Note+=FString::Printf(TEXT(" blocked_segment=%d hit=%s cm=%.2f"),I,*GetNameSafe(Hit.GetComponent()),Hit.Distance);
				return false;
			}
			Length+=FVector::Dist(A,Z)*.01;
		}
		Note+=FString::Printf(TEXT(" route_m=%.2f sweeps=%d"),Length,Path.Num()-1);
		return bSupported && FMath::Abs(Height-162.6)<5. && Offset>=77. && Offset<=110.;
	}

	inline bool Verify(const ASpaceSite& Site, const AActor* Player, int32 Id, const FVector& Eye,
		const FVector& Forward, float Fov, FString& Note)
	{
		const auto& Lens=View(Id);
		const auto* B=Address(Site,Lens);
		if (!B) { Note+=TEXT(" homes_survey=0 missing_address"); return false; }
		const FVector From=At(Site,*B,Lens.Eye);
		const FVector Direction=(At(Site,*B,Lens.Aim)-From).GetSafeNormal();
		const double Drift=FVector::Dist(From,Eye);
		const bool bLens=Drift<2. && FVector::DotProduct(Forward,Direction)>.99999 && FMath::Abs(Fov-Lens.Fov)<.05f;
		const bool bGeometry=Architecture(Site,*B,Lens,Note);
		const bool bDoors=Doors(Site,*B,Lens,Note);
		const bool bSweep=Clearance(Site,*B,Lens,Player,Note);
		const bool bPass=bLens && bGeometry && bDoors && bSweep;
		Note+=FString::Printf(TEXT(" homes_survey=%d hall=%s lens=%d art=%d doors=%d path=%d drift_cm=%.3f"),
			bPass,*B->BuildingId,bLens,bGeometry,bDoors,bSweep,Drift);
		return bPass;
	}
}
