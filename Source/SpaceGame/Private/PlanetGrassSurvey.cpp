// Stationary full-frame comparison. Build the field from the very same
// procedural terrain sections as the shot. Gameplay never selects these
// camera-specific batches or reads their per-vertex site channels.
#include "PlanetActor.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "PlanetChunkMesh.h"
#include "PlanetGrassDepth.h"
#include "PlanetGrassOffsets.h"
#include "PlanetUnreal.h"
#include "PlanetWoodland.h"
#include "ProceduralMeshComponent.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

void APlanetActor::ClearGrassSurvey()
{
	if (!GrassLens.IsSet()) { return; }
	for (auto& Patch : SurveyGrass)
	{
		if (Patch) { Patch->DestroyComponent(); }
	}
	SurveyGrass.Reset();
	GrassLens.Reset();
	bVistaLayerHintDirty = true;
	bUpToDate = false;
	SurveyGrassReadyAt = -1.;
	bFieldFrustum = bSurveyExtension = bSurveyBuilt = bSurveySucceeded = false;
	SurveyGroups = 0;
	SurveyTufts = 0;
	SurveyLastM = 0.;
}

void APlanetActor::MoveGrassSurvey(const FTransform& Eye, float Fov)
{
	if (FieldPixels.X <= 0 || FieldPixels.Y <= 0) { return; }
	const auto Axis = [&Eye](EAxis::Type Index)
	{
		return PlanetUnreal::ToPlanetPosition(Eye.GetUnitAxis(Index)*100.);
	};
	GrassLens.Emplace(ToPlanetM(Eye.GetLocation()), Axis(EAxis::X), Axis(EAxis::Y), Axis(EAxis::Z),
		double(Fov), double(FieldPixels.X)/FieldPixels.Y);
}

void APlanetActor::SetGrassSurvey(const FTransform& Eye, float Fov, FIntPoint Viewport, bool bExtend)
{
	ClearGrassSurvey();
	if (Viewport.X <= 0 || Viewport.Y <= 0) { Viewport = FIntPoint(1920,1080); }
	FieldPixels = Viewport;
	MoveGrassSurvey(Eye,Fov);
	bSurveyExtension = bExtend;
	bFieldFrustum = FParse::Param(FCommandLine::Get(), TEXT("FieldFrustum"));
	bVistaLayerHintDirty = true;
	bUpToDate = false;
	UE_LOG(LogTemp, Display, TEXT("[field-view] pixels=%dx%d horizontal=%.2f extension=%d"), Viewport.X, Viewport.Y, Fov, int(bExtend));
}

bool APlanetActor::PrepareGrassSurvey(bool& bValid)
{
	if (!GrassLens.IsSet()) { return true; }
	int32 RequestedMode = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("ArdenGrassLOD="),RequestedMode) && RequestedMode)
	{
		if (bFieldFailed || !FieldMode) { bValid=false; return true; }
		if (!StreamField()) { SurveyGrassReadyAt=-1.; return false; }
	}
	if (bSurveyExtension && !bSurveyBuilt)
	{
		bSurveyBuilt = true;
		bSurveySucceeded = PopulateSurveyGrass();
	}
	if (bSurveyExtension && !bSurveySucceeded)
	{
		bValid = false;
		return true;
	}
	for (const auto& Patch : SurveyGrass)
	{
		if (!Patch || Patch->IsAsyncBuilding() || !Patch->IsTreeFullyBuilt()) { return false; }
	}
	// Keep tree construction, skinning the landscape, and Nanite page requests
	// out of the static view timing. Identical warmup for the direct control.
	const double Now = FPlatformTime::Seconds();
	if (SurveyGrassReadyAt < 0.) { SurveyGrassReadyAt = Now; }
	return Now-SurveyGrassReadyAt > 8.;
}


namespace
{
	struct FSurveyPlantBatch
	{
		TArray<FTransform> Transforms;
		TArray<FVector4f> LeafData;
	};

	struct FSurveyGroundPoint
	{
		planet::Vec3d Position;
		planet::grass::Point2 Grid;
	};

	// Measure the current view against the opaque terrain including the skirts.
	// Only the surface triangles can grow plants.
	struct FSurveyChunk
	{
		const FProcMeshSection* Section;
		FTransform ToWorld;
		int32 SurfaceIndexCount;
		uint64 Id;
	};
}

bool APlanetActor::PopulateSurveyGrass()
{
	TRACE_CPUPROFILER_EVENT_SCOPE(SpaceGrassSurvey);
	namespace Field = planet::grass;
	const double StartTime = FPlatformTime::Seconds();
	const auto& Lens = GrassLens.GetValue();
	const auto& TerrainModel = Terrain();
	const uint32 Seed = TerrainModel.params().seed;
	const double Radius = TerrainModel.radiusM();
	int32 Mode = 3;
	float Fraction = 1.f;
	FParse::Value(FCommandLine::Get(), TEXT("FieldCover="), Mode);
	FParse::Value(FCommandLine::Get(), TEXT("GrassFraction="), Fraction);
	if (Mode != 3 || Fraction != 1.f || VisualConfig.Archetype != EPlanetArchetype::Earthlike ||
		!TerrainModel.params().living || !FParse::Param(FCommandLine::Get(),TEXT("FullFrameGrass")))
	{
		UE_LOG(LogTemp, Error, TEXT("[field-geometry] Full-frame survey requires Arden and full-density individual grass"));
		return false;
	}
	const FLayer* Source[3] = {};
	for (const auto& Layer : Layers)
	{
		if (Layer.GrassTier != INDEX_NONE) { Source[Layer.GrassTier] = &Layer; }
	}
	if (!Source[0] || !Source[1] || !Source[2]) { return false; }
	const auto Weights = Field::layerWeights(Radius);
	const bool bShelter = !FParse::Param(FCommandLine::Get(), TEXT("PriorSedge"))
		&& !FParse::Param(FCommandLine::Get(), TEXT("NoWoodland")) && !FParse::Param(FCommandLine::Get(), TEXT("NoDuff"));
	// The five Arden survey frusta end before 6.83 km. The guard includes
	// crowns across the silhouette and permits verifying a wider envelope.
	float ExtentM = 7400.f;
	FParse::Value(FCommandLine::Get(), TEXT("SurveyGrassM="), ExtentM);
	ExtentM = FMath::Clamp(ExtentM, 100.f, 12000.f);
	const int32 HalfExtent = FMath::CeilToInt(ExtentM / Field::pitch);
	const int32 Side = 2*HalfExtent + 1;
	const auto Up = planet::normalized(Lens.eye);
	const auto East = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.), Up));
	const auto North = planet::cross(Up, East);
	const FVector EastUE = PlanetUnreal::Direction(East);
	// Use the camera's ground point, common to all five views. A sub-cell
	// camera rebase leaves the lattice, orientations and species choices fixed.
	const auto Centre = Up*Radius;
	const FVector AnchorCm = PlanetUnreal::Position(Centre);
	const bool bStrataLOD = FParse::Param(FCommandLine::Get(), TEXT("StrataLOD"));
	const auto ToSurface = [this](const FTransform& ToWorld, const FProcMeshVertex& V)
	{
		return ToPlanetM(ToWorld.TransformPosition(V.Position));
	};
	TArray<FSurveyChunk> Chunks;
	Field::DepthBuffer Depth;
	if (!Depth.reset(FieldPixels.X, FieldPixels.Y, FMath::RadiansToDegrees(2.*FMath::Atan(Lens.tx)),
		.05, Field::Faces::Negative)) { return false; }
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(SpaceGrassHorizon);
		TArray<planet::Vec3d> Projected;
		for (const auto& Entry : ShownChunks)
		{
			UProceduralMeshComponent* Tile = Entry.Value.Get();
			if (!Tile || !Tile->IsVisible() || !Tile->GetNumSections() ||
				!Lens.intersects(ToPlanetM(Tile->Bounds.Origin), Tile->Bounds.SphereRadius*.01+5.)) { continue; }
			const auto* Section = Tile->GetProcMeshSection(0);
			if (!Section || !Section->bSectionVisible) { continue; }
			const auto& Vertices = Section->ProcVertexBuffer;
			const auto& Indices = Section->ProcIndexBuffer;
			const FTransform& ToWorld = Tile->GetComponentTransform();
			const auto TileNode = planet::unpackNodeId(Entry.Key);
			const int32 Resolution = bStrataLOD ? planet::strataLandscape(TerrainModel,TileNode).resolution
				: planet::landscapeResolution(TerrainModel,TileNode);
			const int32 SurfaceEnd = 6*Resolution*Resolution;
			if (SurfaceEnd > Indices.Num() || Resolution < 1 || (Resolution+1)*(Resolution+1) > Vertices.Num()) { return false; }
			Projected.Reset(Vertices.Num());
			for (const auto& Vertex : Vertices)
			{
				Projected.Add(Lens.camera(ToSurface(ToWorld,Vertex)));
			}
			for (int32 I = 2; I < Indices.Num(); I += 3)
			{
				Depth.addTriangle(Projected[Indices[I-2]], Projected[Indices[I-1]], Projected[Indices[I]]);
			}
			if (planet::length(ToPlanetM(Tile->Bounds.Origin)-Lens.eye) <= ExtentM + Tile->Bounds.SphereRadius*.01)
			{
				Chunks.Add(FSurveyChunk{Section, ToWorld, SurfaceEnd, Entry.Key});
			}
		}
		Depth.build();
	}
	// Finer surface wins at an exact mixed-LOD seam. Ordering also makes
	// the per-component instance stream repeatable across two runs.
	Chunks.Sort([](const FSurveyChunk& A, const FSurveyChunk& B)
	{
		const auto LevelA=planet::unpackNodeId(A.Id).level, LevelB=planet::unpackNodeId(B.Id).level;
		return LevelA!=LevelB ? LevelA>LevelB : A.Id<B.Id;
	});
	const double DepthDone = FPlatformTime::Seconds();
	const bool bSquare = FParse::Param(FCommandLine::Get(),TEXT("SquareGrass"));
	int32 MovedGroups = 0;
	TBitArray<> Visited(false, Side*Side);
	FSurveyPlantBatch Batches[3][8];
	int32 Tiles = 0, Hidden = 0, Covered = 0, FarEdge = 0, SampledEdge = 0;
	int64 EstimatedInView = 0;
	double Requested = 0., Farthest = 0.;
	TArray<FSurveyGroundPoint> Points;
	for (const FSurveyChunk& Chunk : Chunks)
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(SpaceGrassPlace);
		const auto& Vertices = Chunk.Section->ProcVertexBuffer;
		const auto& Indices = Chunk.Section->ProcIndexBuffer;
		const int32 PointSide = FMath::RoundToInt(FMath::Sqrt(double(Chunk.SurfaceIndexCount/6))) + 1;
		Points.Reset(Vertices.Num());
		for (const auto& V : Vertices)
		{
			const auto P = ToSurface(Chunk.ToWorld,V);
			Points.Add(FSurveyGroundPoint{P, {planet::dot(P-Centre,East)/Field::pitch, planet::dot(P-Centre,North)/Field::pitch}});
		}
		for (int32 I=2; I<Chunk.SurfaceIndexCount; I+=3)
		{
			const int32 IA=Indices[I-2], IB=Indices[I-1], IC=Indices[I];
			const auto& A=Vertices[IA]; const auto& B=Vertices[IB]; const auto& C=Vertices[IC];
			if (A.UV0.X<=0. && B.UV0.X<=0. && C.UV0.X<=0.) { continue; }
			const auto& PA=Points[IA]; const auto& PB=Points[IB]; const auto& PC=Points[IC];
			const auto Along=PB.Position-PA.Position, Across=PC.Position-PA.Position;
			const auto Normal = planet::normalized(planet::cross(Along,Across));
			const double CosSlope = planet::dot(Normal,Up);
			if (CosSlope<.25) { continue; }
			const FVector NormalUE = PlanetUnreal::Direction(Normal);
			const auto Orientation = FRotationMatrix::MakeFromZX(NormalUE, EastUE).ToQuat();
			Field::raster(PA.Grid,PB.Grid,PC.Grid,HalfExtent,[&](int X,int Y,double WA,double WB,double WC)
			{
				const int32 Address = X+HalfExtent+(Y+HalfExtent)*Side;
				if (Visited[Address]) { return; }
				const auto Point = PA.Position + Along*WB + Across*WC;
				const double Range = planet::length(Point-Lens.eye);
				if (Range>ExtentM || !Lens.intersects(Point,4.)) { return; }
				Visited[Address] = true;
				const auto CameraPoint = Lens.camera(Point);
				if (!Depth.visible(CameraPoint,4.)) { ++Hidden; return; }
				const auto Site = A.UV0*WA+B.UV0*WB+C.UV0*WC;
				if (Site.X<=0.) { return; }
				const auto Direction = planet::normalized(Point);
				double Needed = 1.;
				if (Range<850.)
				{
					for (int32 Tier=0; Tier!=3; ++Tier)
					{
						const auto& Layer = *Source[Tier];
						if (Layer.CellInstances.Contains(planet::packNodeId(planet::nodeContaining(Direction,Layer.CellLevel))))
						{
							Needed -= Weights[Tier];
						}
					}
				}
				if (Needed<1.e-7) { ++Covered; return; }
				const double Forest = A.UV2.X*WA+B.UV2.X*WB+C.UV2.X*WC;
				const double Flow = A.UV1.X*WA+B.UV1.X*WB+C.UV1.X*WC;
				auto Growth = planet::groundGrowthAt(Direction*Radius,Seed,Forest,Flow);
				if (bShelter) { planet::shelterForestFloor(Growth,Direction*Radius,Seed,Forest); }
				const double Target = Site.X * FMath::Clamp(Growth.grassChance,0.,1.) * Needed
					* Field::pitch * Field::pitch * Field::nominalSitesM2;
				if (!(Target>0.)) { return; }
				++Tiles;
				const uint64 Hash = Field::key(X,Y,Seed);
				const bool bCentre = Lens.intersects(Point,0.) && Depth.visible(CameraPoint,.15,0.,.15);
				if (Range>ExtentM-5.)
				{
					if (bCentre) { ++FarEdge; }
					if (Depth.exposedSamples(CameraPoint,4.,1.,.15)) { ++SampledEdge; }
				}
				Farthest = FMath::Max(Farthest,Range);
				Requested += Target;
				const double Height = planet::length(Point)-Radius;
				const double Dry = 1.-planet::smoothstep(.2,.6,TerrainModel.climateAt(Direction,Height).moisture);
				const float Age = float(.52*planet::hashToUnit(planet::mix64(Hash^0xDABE69AF41ull))+.48*Growth.senescence);
				const FVector4f Soil(float(Dry),float(Growth.shade),float(Growth.phase),Age);
				const FVector Location = PlanetUnreal::Position(Point-Centre) - NormalUE;
				// Split the expected population, not the number of instances.
				// The two tall pasture species carry equal native selection weight.
				const double Tall = FMath::Clamp(Site.Y,0.,1.);
				const double Share[3] = {1.-Tall, .5*Tall, .5*Tall};
				for (int32 Type=0; Type<3; ++Type)
				{
					const uint64 Choice = planet::mix64(Hash^((Type+1)*0x9E3779B97F4A7C15ull));
					Field::groups(Target*Share[Type],Choice,[&](int Level,int Copy)
					{
						FVector DrawLocation = Location;
						FQuat DrawOrientation = Orientation;
						double Yaw = ((int32(Choice&3)+Copy)&3)*(UE_PI*.5);
						if (!bSquare)
						{
							const auto Plan = Field::offsets::plan(X,Y,Type,Copy,Choice);
							Yaw = Plan.spin;
							const auto Hit = Field::offsets::contact(PointSide,
								[&](int32 Vertex){ return Points[Vertex].Grid; },
								{IA,IB,IC,WA,WB,WC,false},X,Y,Plan.offset);
							if (Hit.moved)
							{
								const auto& Anchor = Points[Hit.a].Position;
								const auto IAxis = Points[Hit.b].Position-Anchor;
								const auto JAxis = Points[Hit.c].Position-Anchor;
								const auto DrawNormal = planet::normalized(planet::cross(IAxis,JAxis));
								if (planet::dot(DrawNormal,Up) >= .25)
								{
									const auto DrawPoint = Anchor+IAxis*Hit.wb+JAxis*Hit.wc;
									const auto DrawUp = PlanetUnreal::Direction(DrawNormal);
									DrawOrientation = FRotationMatrix::MakeFromZX(DrawUp,EastUE).ToQuat();
									DrawLocation = PlanetUnreal::Position(DrawPoint-Centre)-DrawUp;
									++MovedGroups;
								}
							}
						}
						const FQuat Spin(FVector::UpVector,Yaw);
						const FQuat Rotation = DrawOrientation*Spin;
						const double Stretch = FMath::Min(1.18,1./CosSlope);
						const double Width = Growth.grassSpread*FMath::Sqrt(Stretch);
						const FVector Scale(Width, Width, Growth.grassHeight);
						auto& Batch = Batches[Type][Level-1];
						Batch.Transforms.Emplace(Rotation,DrawLocation,Scale);
						Batch.LeafData.Add(Soil);
						SurveyTufts += Field::roots[Level];
						if (bCentre) { EstimatedInView += Field::roots[Level]; }
						++SurveyGroups;
						SurveyLastM = FMath::Max(SurveyLastM, Range);
					});
				}
			});
		}
	}

	const double Placed = FPlatformTime::Seconds();
	// No partial success. Abort a misconfigured run before exceeding the
	// shared GPUScene address space. The ordinary scene stays untouched.
	if (SurveyGroups>9000000 || (Tiles>100 && SurveyTufts==0))
	{
		UE_LOG(LogTemp, Error, TEXT("[field-geometry] unusable population %d groups, %lld tufts"),SurveyGroups, SurveyTufts);
		return false;
	}
	const TCHAR* Names[] = {TEXT("WildGrassVlkhcbxia"), TEXT("RoughMeadowGrassSkfjj"), TEXT("WildGrassVczndjqja")};
	int32 Uploaded = 0;
	for (int32 Type=0; Type<3; ++Type)
	{
		const FString SourceName = FString(TEXT("SM_MS_")) + Names[Type];
		const int32 MeshIndex = CoverMeshes.IndexOfByPredicate([&](const TObjectPtr<UStaticMesh>& Mesh)
		{
			return Mesh && Mesh->GetName()==SourceName;
		});
		if (MeshIndex==INDEX_NONE) { return false; }
		const auto* Override = Understory.Find(MeshIndex);
		for (int32 Level=1; Level<=8; ++Level)
		{
			auto& Batch = Batches[Type][Level-1];
			if (Batch.Transforms.IsEmpty()) { continue; }
			TRACE_CPUPROFILER_EVENT_SCOPE(SpaceGrassUpload);
			const FString Name = FString::Printf(TEXT("SM_Field_MS_%s_D%d"),Names[Type],Level);
			const FString Package = TEXT("/Game/Planet/GrassPatches/FullField/") + Name;
			UStaticMesh* Mesh = FPackageName::DoesPackageExist(Package)
				? LoadObject<UStaticMesh>(nullptr, *(Package + TEXT(".") + Name)) : nullptr;
			if (!Mesh || !Mesh->HasValidNaniteData() || Mesh->GetMaterial(0)!=CoverMeshes[MeshIndex]->GetMaterial(0))
			{
				UE_LOG(LogTemp, Error, TEXT("[field-geometry] missing or incompatible scanned grass %s"),*Package);
				return false;
			}
			auto* Patch = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
			SurveyGrass.Add(Patch);
			Patch->SetMobility(EComponentMobility::Movable);
			Patch->SetupAttachment(Root);
			Patch->SetRelativeLocation(AnchorCm);
			Patch->SetStaticMesh(Mesh);
			Patch->SetCollisionProfileName(TEXT("NoCollision"));
			Patch->SetCanEverAffectNavigation(false);
			Patch->SetCastShadow(false);
			Patch->bAffectDynamicIndirectLighting = false;
			Patch->bAffectDistanceFieldLighting = false;
			Patch->bCastFarShadow = false;
			Patch->bUseAsOccluder = false;
			Patch->bEvaluateWorldPositionOffset = false;
			Patch->SetCullDistances(0,0);
			Patch->SetNumCustomDataFloats(4);
			if (Override && Override->Get()) { Patch->SetMaterial(0, Override->Get()); }
			Patch->bAutoRebuildTreeOnInstanceChanges = false;
			Patch->RegisterComponent();
			Patch->AddInstances(Batch.Transforms,false,false,false);
			if (Patch->GetInstanceCount()!=Batch.Transforms.Num()) { return false; }
			Uploaded += Patch->GetInstanceCount();
			static_assert(sizeof(FVector4f)==4*sizeof(float));
			static_cast<UInstancedStaticMeshComponent*>(Patch)->SetCustomData(0,Batch.LeafData.Num()-1,
				TConstArrayView<float>(&Batch.LeafData[0].X,Batch.LeafData.Num()*4),false);
			Patch->BuildTreeIfOutdated(true,false);
			Patch->MarkRenderStateDirty();
			Batch.Transforms.Empty();
			Batch.LeafData.Empty();
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[field-geometry] grassSites=%d hidden=%d directTiles=%d target=%.0f groupedTufts=%lld groups=%d uploaded=%d meshes=%d centreTufts=%lld fieldLast=%.2fm candidateLast=%.2fm extent=%.0fm edge=%d exposedEdge=%d depth=%.3fs place=%.3fs upload=%.3fs offsetGroups=%d"),
		Tiles,Hidden,Covered,Requested,SurveyTufts,SurveyGroups,Uploaded,SurveyGrass.Num(),EstimatedInView,SurveyLastM,Farthest,ExtentM,FarEdge,SampledEdge,
		DepthDone-StartTime,Placed-DepthDone,FPlatformTime::Seconds()-Placed,MovedGroups);
	return Uploaded==SurveyGroups && SampledEdge==0;
}
