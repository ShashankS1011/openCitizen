#include "SpaceCaravan.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "PlanetTracks.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceSite.h"

namespace SpaceCaravan
{
	static const FName YardTag(TEXT("KarrisCaravan"));

	// Every mesh in Caravan.json is authored with its ground contact at
	// local Z=0 (+/- 3 mm). Checked against the source vertex positions by
	// test_caravan_feet. The Nanite culling bounds can overreach the floor
	// by more than a metre on the salvaged shack.
	static FVector PlacementFoot(const FBox& Box)
	{
		static const bool bOld=FParse::Param(FCommandLine::Get(),TEXT("PriorYardBounds"));
		return FVector(Box.GetCenter().X,Box.GetCenter().Y,bOld ? Box.Min.Z : 0.);
	}

	// Sample across the actual footprint on the fully graded planet.
	// The terrain outside the walls blends back into the original dunes.
	// A height interpolated from the static city grid can float metres
	// over the ground out here. Reject abrupt steps across tent poles.
	static bool Place(const ASpaceSite& Site, const APlanetActor& Planet, const UStaticMesh& Mesh,
		FVector2D XY, double Yaw, double Scale, FTransform& Pose)
	{
		const FTransform City = Site.GetActorTransform();
		const FBox Box = Mesh.GetBoundingBox();
		const FVector Floor = PlacementFoot(Box) * Scale;
		const FVector Extent = Box.GetExtent() * Scale;
		if (!Box.IsValid || Extent.GetMax()>1800.) { return false; }
		const FQuat Heading(FVector::UpVector,FMath::DegreesToRadians(-Yaw));
		const FVector X = Heading.GetAxisX(), Y = Heading.GetAxisY();
		const FVector At(XY.X*100.,-XY.Y*100.,0.);
		auto Z = [&](const FVector& Local)
		{
			return City.InverseTransformPosition(Planet.GroundUnder(City.TransformPosition(Local))).Z;
		};
		const double A = FMath::Max(45.,Extent.X*.86), B = FMath::Max(45.,Extent.Y*.86);
		const double LL=Z(At-X*A-Y*B), LH=Z(At-X*A+Y*B);
		const double HL=Z(At+X*A-Y*B), HH=Z(At+X*A+Y*B);
		const double Centre=Z(At);
		const double Mean=(LL+LH+HL+HH)*.25;
		const double DX=(HL+HH-LL-LH)*.25/A, DY=(LH+HH-LL-HL)*.25/B;
		const double Twist=FMath::Abs(LL+HH-LH-HL)*.25;
		if (DX*DX+DY*DY>.077 || Twist>24. || FMath::Abs(Centre-Mean)>35.) { return false; }
		const FVector Up=(FVector::UpVector-X*DX-Y*DY).GetSafeNormal();
		const FQuat Facing=FRotationMatrix::MakeFromZX(Up,X).ToQuat();
		const double Sink=FMath::Min(4.1,Extent.Z*.044);
		const FVector Origin = At + FVector(0,0,FMath::Min(Centre,Mean-Twist*.6)-Sink) - Facing.RotateVector(Floor);
		Pose=FTransform(Facing, Origin, FVector(Scale));
		return !Pose.ContainsNaN();
	}

	static bool Grade(planet::YardGrading& Yards, const planet::TerrainModel::Site& Datum, const FTransform& City,
		const APlanetActor& Planet, const UStaticMesh& Mesh, const FTransform& Pose)
	{
		const FBox Box=Mesh.GetBoundingBox();
		const FVector Bottom=PlacementFoot(Box);
		const FVector Base=City.TransformPosition(Pose.TransformPosition(Bottom));
		const planet::Vec3d P=Planet.ToPlanetM(Base), Unit=planet::normalized(P);
		const double R0=Planet.Terrain().radiusM()+Datum.heightM;
		const FVector East=PlanetUnreal::Direction(Datum.east);
		const FVector North=PlanetUnreal::Direction(Datum.north);
		const FVector Normal=City.TransformVectorNoScale(Pose.GetUnitAxis(EAxis::Z));
		const FVector X=City.TransformVectorNoScale(Pose.GetUnitAxis(EAxis::X));
		const double Dot=Normal.Dot(PlanetUnreal::Direction(Datum.dir));
		const FVector2D Axis=FVector2D(X.Dot(East),X.Dot(North)).GetSafeNormal();
		if (Dot<.88 || Axis.IsNearlyZero()) { return false; }
		const FVector Extent=Box.GetExtent()*City.GetScale3D()*Pose.GetScale3D()*.01;
		// Keep posts and small crates buried by a couple of centimetres.
		// The level area extends past the feet so coarse triangles at the
		// edge of a tile don't drop away underneath the nearest corner.
		const double Embed=FMath::Clamp(.044*Extent.Z,.015,.041);
		const double Half=FMath::Max(Extent.X,Extent.Y);
		return Yards.add({planet::dot(Unit,Datum.east)*R0,planet::dot(Unit,Datum.north)*R0,
			planet::dot(P,Datum.dir)-R0+Embed,FMath::Max(.2,Extent.X),FMath::Max(.2,Extent.Y),
			Axis.X,Axis.Y,-Normal.Dot(East)/Dot,-Normal.Dot(North)/Dot,
			FMath::Clamp(.68+Half*.22,.78,1.55),FMath::Clamp(1.68+Half*1.16,2.4,6.8)});
	}

	// Use the existing plant and large-rock exclusion for the occupied
	// portions of the fitted yards. Leave the broken banks, small stones,
	// and the original clearing IDs and random seeds alone.
	static int32 ReserveFloor(planet::TrackBed& Bed, UHierarchicalInstancedStaticMeshComponent& Group,
		const FTransform& SiteFrame)
	{
		const UStaticMesh* Mesh = Group.GetStaticMesh();
		if (!Mesh || !Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisFringe/SM_kf01_"))) { return 0; }
		const FString Kind = Mesh->GetName();
		if (Kind.EndsWith(TEXT("_shale")) || Kind.EndsWith(TEXT("_bank")) || Kind.EndsWith(TEXT("_rampart")))
		{
			return 0;
		}
		FBox Box = Mesh->GetBoundingBox();
		if (!Box.IsValid) { return 0; }
		// The arms above the lifting shoe and the comb project well past
		// the floor. Use just their actual fixed bases.
		if (Kind.EndsWith(TEXT("_derrick")) || Kind.EndsWith(TEXT("_dewcomb")))
		{
			const double Half = Kind.EndsWith(TEXT("_derrick")) ? 3.61 : 4.12;
			Box = FBox(FVector(-Half,-Half,0.)*100., FVector(Half,Half,1.)*100.);
		}
		constexpr double ToM = .01;
		const FVector Size = Box.GetSize()*ToM;
		if (Size.X < .6 || Size.X > 25. || Size.Y < .6 || Size.Y > 18.) { return 0; }
		const int32 Columns = FMath::CeilToInt(Size.X / 13.);
		const int32 Rows = FMath::CeilToInt(Size.Y / 1.6);
		const double Band = Size.Y / Rows;
		int32 Count = 0;
		for (int32 I=0; I<Group.GetInstanceCount(); ++I)
		{
			FTransform Pose;
			if (!Group.GetInstanceTransform(I, Pose, true)) { continue; }
			const FTransform Local = Pose.GetRelativeTransform(SiteFrame);
			for (int32 Row=0; Row<Rows; ++Row)
			{
				const double Y = Box.Min.Y*ToM + (Row+.5)*Band;
				// Each band stays under TrackBed's 16 m segment limit. The
				// half-width and existing plant shoulder cover both corners.
				for (int32 Col=0; Col<Columns; ++Col)
				{
					const double X0 = Box.Min.X*ToM + .23 + Col*(Size.X-.46)/Columns;
					const double X1 = Box.Min.X*ToM + .23 + (Col+1)*(Size.X-.46)/Columns;
					const FVector A = Local.TransformPosition(FVector(X0, Y, 0.)*100.)*ToM;
					const FVector B = Local.TransformPosition(FVector(X1, Y, 0.)*100.)*ToM;
					if (Bed.add(A.X, -A.Y, B.X, -B.Y, .5*Band)) { ++Count; }
				}
			}
		}
		return Count;
	}

	std::shared_ptr<const planet::YardGrading> AddYards(ASpaceSite& Site, APlanetActor& Planet, bool bGrade)
	{
		const double Start = FPlatformTime::Seconds();
		using FGroup = UHierarchicalInstancedStaticMeshComponent;
		TInlineComponentArray<FGroup*> Groups(&Site);
		TMap<FString,FGroup*> Sources;
		for (FGroup* Group : Groups)
		{
			if (!IsValid(Group) || !Group->GetStaticMesh()) { continue; }
			if (Group->ComponentHasTag(YardTag)) { return {}; }
			Sources.FindOrAdd(Group->GetStaticMesh()->GetName(),Group);
		}
		FString Text;
		TSharedPtr<FJsonObject> Plan;
		const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
		if (!FFileHelper::LoadFileToString(Text,*(FPaths::ProjectContentDir()/TEXT("Data/Caravan.json"))) ||
			!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan) || !Plan ||
			Plan->GetStringField(TEXT("site")) != TEXT("mos_karran_v2") || Plan->GetIntegerField(TEXT("seed"))!=202612 ||
			Plan->GetIntegerField(TEXT("width"))!=3584 || !Plan->TryGetArrayField(TEXT("instances"),Rows) ||
			!Rows || Rows->Num()>1600)
		{
			UE_LOG(LogTemp, Warning, TEXT("[caravan] Missing or incompatible approach data"));
			return {};
		}
		if (!FParse::Param(FCommandLine::Get(),TEXT("PriorTrackBed")))
		{
			const TArray<TSharedPtr<FJsonValue>>* Lanes=nullptr;
			auto Bed=std::make_shared<planet::TrackBed>();
			bool bValid=Plan->TryGetArrayField(TEXT("lanes"),Lanes) && Lanes &&
				!Lanes->IsEmpty() && Lanes->Num()<=6000;
			if (bValid)
			{
				for (const auto& Lane : *Lanes)
				{
					const TArray<TSharedPtr<FJsonValue>>* Values=nullptr;
					if (!Lane || !Lane->TryGetArray(Values) || !Values || Values->Num()!=5)
					{
						bValid=false;
						break;
					}
					double P[5]={};
					for (int32 Axis=0; Axis<5; ++Axis)
					{
						const auto& V=(*Values)[Axis];
						if (!V || !V->TryGetNumber(P[Axis])) { bValid=false; break; }
					}
					if (!bValid || !Bed->add(P[0],P[1],P[2],P[3],P[4]))
					{
						bValid=false;
						break;
					}
				}
			}
			if (bValid)
			{
				if (FParse::Param(FCommandLine::Get(), TEXT("KharisFringe")))
				{
					int32 Added = 0;
					for (FGroup* Group : Groups)
					{
						if (IsValid(Group)) { Added += ReserveFloor(*Bed, *Group, Site.GetActorTransform()); }
					}
					UE_LOG(LogTemp, Display, TEXT("[kharis-fringe] %d fitted ground strokes"), Added);
				}
				Planet.SetTrackBed(Bed);
				UE_LOG(LogTemp,Display,TEXT("[caravan] %d road strokes registered"),Lanes->Num());
			}
			else
			{
				UE_LOG(LogTemp,Warning,TEXT("[caravan] No valid route survey for vegetation"));
			}
		}
		std::shared_ptr<planet::YardGrading> Grading;
		const planet::TerrainModel::Site* Datum=nullptr;
		const FTransform City=Site.GetActorTransform();
		if (bGrade)
		{
			const planet::Vec3d Unit=planet::normalized(Planet.ToPlanetM(City.GetLocation()));
			for (const auto& Candidate : Planet.Terrain().sites())
			{
				if (planet::length(Candidate.dir-Unit)*Planet.Terrain().radiusM()<1.)
				{
					Datum=&Candidate;
					Grading=std::make_shared<planet::YardGrading>();
					break;
				}
			}
		}
		int32 Missing=0, Steep=0, Placed=0;
		TMap<FGroup*,TArray<FTransform>> ByMesh;
		TSet<FString> Unavailable;
		for (const auto& Row : *Rows)
		{
			const TArray<TSharedPtr<FJsonValue>>* Values=nullptr;
			if (!Row || !Row->TryGetArray(Values) || Values->Num()!=5) { continue; }
			const auto& V=*Values;
			const FString Key = TEXT("SM_")+V[0]->AsString();
			FGroup* Source=Sources.FindRef(Key);
			if (!Source)
			{
				++Missing;
				if (!Unavailable.Contains(Key))
				{
					UE_LOG(LogTemp, Display, TEXT("[caravan] no site mesh %s"),*Key);
					Unavailable.Add(Key);
				}
				continue;
			}
			const FVector2D XY(V[1]->AsNumber(),V[2]->AsNumber());
			const double Scale = V[4]->AsNumber();
			FTransform Pose;
			if (XY.SizeSquared()>1.3e6 || Scale<.6 || Scale>1.5 ||
				!Place(Site,Planet,*Source->GetStaticMesh(),XY,V[3]->AsNumber(),Scale,Pose))
			{
				++Steep;
				continue;
			}
			if (Grading && !Grade(*Grading,*Datum,City,Planet,*Source->GetStaticMesh(),Pose))
			{
				++Steep;
				continue;
			}
			ByMesh.FindOrAdd(Source).Add(Pose);
			++Placed;
		}
		// Keep the city meshes and assigned materials, with separate bounds
		// and draw distances for the farms. Existing instance IDs stay stable.
		for (const auto& Pair : ByMesh)
		{
			FGroup* Source=Pair.Key;
			FGroup* Group=NewObject<FGroup>(&Site);
			Group->ComponentTags.Add(YardTag);
			Group->SetupAttachment(Site.GetRootComponent());
			Group->SetMobility(EComponentMobility::Movable);
			Group->SetStaticMesh(Source->GetStaticMesh());
			Group->SetNumCustomDataFloats(6);
			for (int32 I=0; I<Source->GetNumMaterials(); ++I) { Group->SetMaterial(I,Source->GetMaterial(I)); }
			Group->SetCanEverAffectNavigation(false);
			Group->SetCollisionProfileName(TEXT("BlockAll"));
			Group->SetGenerateOverlapEvents(false);
			const float Radius=Group->GetStaticMesh()->GetBounds().SphereRadius;
			Group->SetCullDistances(Radius>260.f?176000:84000,Radius>260.f?230000:125000);
			Group->AddInstances(Pair.Value,false,false,false);
			Group->RegisterComponent();
		}
		UE_LOG(LogTemp, Display, TEXT("[caravan] %d gates, %d routes, %d yards, %d fittings in %d groups, slope=%d missing=%d %.1fms"),
			6,Plan->GetIntegerField(TEXT("routes")),Plan->GetIntegerField(TEXT("yards")),Placed,ByMesh.Num(),Steep,Missing,
			(FPlatformTime::Seconds()-Start)*1000.);
		if (Grading)
		{
			UE_LOG(LogTemp,Display,TEXT("[caravan] %d footings graded to %.1fm"),int32(Grading->count()),Grading->reach());
		}
		return Grading;
	}

	bool GroundCheck(ASpaceSite& Site, APlanetActor& Planet, const FVector& Eye, FString& Note)
	{
		TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Batches(&Site);
		int32 Checked=0,Missing=0,Near=0,Lowest=MAX_int32;
		double Gap=-1.e6, Sink=-1.e6, Residual=0., Nearest=1.e6;
		FString Worst, NearestName;
		for (auto* Batch:Batches)
		{
			if (!Batch || !Batch->ComponentHasTag(YardTag) || !Batch->GetStaticMesh()) { continue; }
			const FBox Box=Batch->GetStaticMesh()->GetBoundingBox();
			// Always probe the original ground plane, including in the control run.
			const FVector Bottom(Box.GetCenter().X,Box.GetCenter().Y,0.);
			const double A=Box.GetExtent().X*.90, B=Box.GetExtent().Y*.90;
			const FVector Offsets[]={{0,0,0},{A,B,0},{A,-B,0},{-A,-B,0},{-A,B,0}};
			for (int32 I=0; I<Batch->GetInstanceCount(); ++I)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(I,Pose,true)) { continue; }
				const double Distance=FVector::Distance(Eye,Pose.TransformPosition(Bottom))*.01;
				if (Distance>63.) { continue; }
				++Near;
				double Peak=-1.e6, Trough=1.e6;
				for (const FVector& Offset:Offsets)
				{
					const FVector Foot=Pose.TransformPosition(Bottom+Offset);
					double Height=0.;
					int32 Level=0;
					if (!Planet.VisibleGround(Foot,Height,Level)) { ++Missing; continue; }
					++Checked;
					const double Model=FVector::DotProduct(Planet.GroundUnder(Foot)-Foot,Planet.UpAt(Foot));
					Residual=FMath::Max(Residual,FMath::Abs(Model-Height));
					Lowest=FMath::Min(Lowest,Level);
					Peak=FMath::Max(Peak,-Height);
					Trough=FMath::Min(Trough,-Height);
					Sink=FMath::Max(Sink,Height);
					if (-Height>Gap)
					{
						Gap=-Height;
						Worst=FString::Printf(TEXT("%s[%d]"),*Batch->GetStaticMesh()->GetName(),I);
					}
				}
				if (Distance<Nearest) { Nearest=Distance; NearestName=Batch->GetStaticMesh()->GetName(); }
				if (Peak>10. || Trough< -24. || Batch->GetStaticMesh()->GetName().Contains(TEXT("shelter")))
				{
					UE_LOG(LogTemp,Display,TEXT("[yard-ground] %s[%d] range %.1fm draw gap %.1f..%.1fcm boxMin %.1f size %s"),
						*Batch->GetStaticMesh()->GetName(),I,Distance,Trough,Peak,Box.Min.Z,*Box.GetSize().ToCompactString());
				}
			}
		}
		const bool bGood=Near>0 && Checked==Near*5 && Missing==0 && Gap<12. && Sink<43.;
		Note+=FString::Printf(TEXT(" facets=%d checked=%d missing=%d LOD=%d gap=%.1f sink=%.1f delta=%.1fcm worst=%s nearest=%s@%.1fm"),
			bGood,Checked,Missing,Lowest,Gap,Sink,Residual,*Worst,*NearestName,Nearest);
		return bGood;
	}
}
