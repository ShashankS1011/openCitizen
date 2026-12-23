// The ground of the open country (PlanetSurface.h): each patch carries a picture of its own colour and
// of what lies there, and one material draws it from boot height to orbit. (Part of PlanetActor.cpp.)
// It is used where the world has its natural country and the material is installed; -PriorGround keeps
// the older ground materials.
namespace CountryGround
{
	const TCHAR* const Package = TEXT("/Game/Planet/M_PlanetGround_Country");

	bool On(const planet::TerrainModel& Terrain)
	{
		static const bool bInstalled = !FParse::Param(FCommandLine::Get(), TEXT("PriorGround")) && FPackageName::DoesPackageExist(Package);
		return bInstalled && Terrain.nature() != nullptr;
	}

	void Halve(TArray<TArray<uint8>>& Mips, int32 Size)
	{
		for (; Size > 1; Size /= 2)
		{
			const TArray<uint8>& From = Mips.Last();
			const int32 Half = Size / 2;
			TArray<uint8> To;
			To.SetNumUninitialized(Half * Half * 4);
			for (int32 Y = 0; Y < Half; ++Y)
			{
				for (int32 X = 0; X < Half; ++X)
				{
					const int32 At = (Y * 2 * Size + X * 2) * 4;
					for (int32 C = 0; C < 4; ++C)
					{
						To[(Y * Half + X) * 4 + C] = uint8((int32(From[At + C]) + From[At + 4 + C] + From[At + Size * 4 + C] + From[At + Size * 4 + 4 + C] + 2) / 4);
					}
				}
			}
			Mips.Add(MoveTemp(To));
		}
	}

	// (On a worker thread.) Half as fine as the picture of the slopes: colour needs no more.
	void Pack(const planet::TerrainModel& Terrain, const planet::NodeId& Node, const planet::ChunkDetail& Detail, const planet::ChunkMesh& Drawn, FPlanetPatch& Patch)
	{
		planet::ChunkCountry Country;
		planet::buildChunkCountry(Terrain, Node, FMath::Max(Detail.size / 2, 16), Country, &Drawn, &Detail);
		if (Country.size <= 0) { return; }
		Patch.CountrySize = Country.size;
		const auto Keep = [&](const std::vector<uint8_t>& From, TArray<TArray<uint8>>& To)
		{
			TArray<uint8>& Top = To.AddDefaulted_GetRef();
			Top.SetNumUninitialized(int32(From.size()));
			for (int32 I = 0; I < Top.Num(); I += 4) // (stored blue, green, red, alpha)
			{
				Top[I] = From[I + 2]; Top[I + 1] = From[I + 1]; Top[I + 2] = From[I]; Top[I + 3] = From[I + 3];
			}
			Halve(To, Country.size);
		};
		Keep(Country.colour, Patch.CountryMips);
		Keep(Country.layers, Patch.LayerMips);
	}

	UTexture2D* Picture(const TArray<TArray<uint8>>& Mips, int32 Size)
	{
		UTexture2D* Texture = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
		Texture->SRGB = false;
		Texture->CompressionSettings = TC_Masks;
		Texture->Filter = TF_Trilinear;
		Texture->AddressX = Texture->AddressY = TA_Clamp;
		Texture->NeverStream = true;
		FTexturePlatformData* Data = Texture->GetPlatformData();
		for (int32 Level = 0; Level < Mips.Num(); ++Level, Size = FMath::Max(Size / 2, 1))
		{
			if (Level > 0) { Data->Mips.Add(new FTexture2DMipMap(Size, Size, 1)); }
			FByteBulkData& Bulk = Data->Mips[Level].BulkData;
			Bulk.Lock(LOCK_READ_WRITE);
			FMemory::Memcpy(Bulk.Realloc(Mips[Level].Num()), Mips[Level].GetData(), Mips[Level].Num());
			Bulk.Unlock();
		}
		Texture->UpdateResource();
		return Texture;
	}

	UMaterialInterface* Material(const FPlanetPatch& Patch)
	{
		if (Patch.CountryMips.IsEmpty()) { return nullptr; }
		static TWeakObjectPtr<UMaterialInterface> Base;
		if (!Base.IsValid())
		{
			UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, *(FString(Package) + TEXT(".") + FPackageName::GetShortName(FString(Package))));
			if (Loaded) { Loaded->AddToRoot(); }
			Base = Loaded;
			UE_LOG(LogTemp, Display, TEXT("[country] ground material %s"), *GetNameSafe(Loaded));
		}
		return Base.Get();
	}

	// The scans that give each world's ground its grain; an empty name keeps the material's own.
	struct FScan { const TCHAR* Layer; const TCHAR* Path; };
	TArray<TPair<FName, UTexture*>> Scans(const EPlanetArchetype World)
	{
		static const FScan Living[] = {{TEXT("Rock"), TEXT("Vesper/Textures/T_TundraLichenedRockVjbode1mw")}, {TEXT("Stones"), TEXT("Arden/Textures/T_GravelGroundVixscfddw")},
			{TEXT("Litter"), TEXT("Arden/Textures/T_ForestFloorVmcjadofw")}, {TEXT("Soil"), TEXT("Arden/Textures/T_SoilMudSgekddoa")},
			{TEXT("Snow"), TEXT("Vesper/Textures/T_FreshWindsweptSnowUehnaazn")}};
		static const FScan Desert[] = {{TEXT("Stones"), TEXT("Kharis/Textures/T_CanyonRockyGroundUlrkbiqdy")}, {TEXT("Sand"), TEXT("Kharis/Textures/T_BrightDesertSandSjzkfega")},
			{TEXT("Soil"), TEXT("Kharis/Textures/T_DryCrackedMudWdrecez")}};
		TArray<TPair<FName, UTexture*>> Out;
		const TConstArrayView<FScan> List = World == EPlanetArchetype::Desert ? TConstArrayView<FScan>(Desert) : TConstArrayView<FScan>(Living);
		for (const FScan& Scan : List)
		{
			const TPair<const TCHAR*, const TCHAR*> Kinds[] = {{TEXT("D"), TEXT("_BC")}, {TEXT("N"), TEXT("_N")}, {TEXT("A"), TEXT("_ORM")}};
			TArray<TPair<FName, UTexture*>> Three;
			for (const auto& Kind : Kinds)
			{
				const FString Asset = FString(TEXT("/Game/Materials/Megascans/Surfaces/")) + Scan.Path + Kind.Value;
				UTexture* Texture = FPackageName::DoesPackageExist(Asset) ? LoadObject<UTexture>(nullptr, *(Asset + TEXT(".") + FPackageName::GetShortName(Asset))) : nullptr;
				if (Texture) { Three.Emplace(FName(FString(Scan.Layer) + Kind.Key), Texture); }
			}
			// (Never parts of two scans together.)
			if (Three.Num() == 3) { Out.Append(Three); }
			UE_LOG(LogTemp, Display, TEXT("[country] %s %s maps=%d"), Scan.Layer, Scan.Path, Three.Num());
		}
		return Out;
	}

	// Where the last standing grass ends.
	double GrassM()
	{
		static const double Reach = []() { double M = 158.; FParse::Value(FCommandLine::Get(), TEXT("FullGrassM="), M); return FMath::Clamp(M, 20., 600.); }();
		return Reach;
	}

	// The land's own meshes tell the texture streamer nothing about how near their pictures are, so it kept those that no other object
	// shows at whatever was left over: litter, soil and grass without a grain at the feet. These few stay whole.
	TArray<TWeakObjectPtr<UTexture2D>>& Kept() { static TArray<TWeakObjectPtr<UTexture2D>> All; return All; }
	void KeepWhole(UMaterialInstanceDynamic* Ground)
	{
		static const bool bLoose = FParse::Param(FCommandLine::Get(), TEXT("LooseScans")); // (for comparison)
		for (const TCHAR* Layer : {TEXT("Rock"), TEXT("Stones"), TEXT("Sand"), TEXT("Plants"), TEXT("Litter"), TEXT("Soil"), TEXT("Snow")})
		{
			for (const TCHAR* Kind : {TEXT("D"), TEXT("N"), TEXT("A")})
			{
				UTexture* Any = nullptr;
				Ground->GetTextureParameterValue(FMaterialParameterInfo(FName(FString(Layer) + Kind)), Any);
				UTexture2D* Scan = Cast<UTexture2D>(Any);
				if (!Scan || Kept().Contains(Scan)) { continue; }
				Kept().Add(Scan);
				if (!bLoose) { Scan->bForceMiplevelsToBeResident = true; Scan->bIgnoreStreamingMipBias = true; }
			}
		}
	}
	void TellScans(const TCHAR* Where)
	{
		FString Line;
		for (const auto& One : Kept())
		{
			if (const UTexture2D* Scan = One.Get()) { Line += FString::Printf(TEXT(" %s %d/%d"), *Scan->GetName(), Scan->GetNumResidentMips(), Scan->GetNumMips()); }
		}
		UE_LOG(LogTemp, Display, TEXT("[country-mips] %s:%s"), Where, *Line);
	}

	// A patch that is drawn finer keeps its old pictures beside the new ones for half a second, and the material goes over from one to
	// the other: else a far slope jumps before one's eyes.
	struct FPast { UTexture* Pictures[3] = {}; float Texels = 0.f, CountryTexels = 0.f; };
	const FName PastNames[3][2] = {{TEXT("Detail"), TEXT("DetailOld")}, {TEXT("Country"), TEXT("CountryOld")}, {TEXT("Layers"), TEXT("LayersOld")}};
	struct FFading { TWeakObjectPtr<UMaterialInstanceDynamic> Ground; double From = 0.; };
	TArray<FFading>& Fading() { static TArray<FFading> All; return All; }
	FPast PastOf(const UMaterialInterface* Any)
	{
		FPast Past;
		const UMaterialInstanceDynamic* Ground = Cast<UMaterialInstanceDynamic>(Any);
		static const bool bJump = FParse::Param(FCommandLine::Get(), TEXT("PriorPictureJump"));
		if (!Ground || bJump) { return Past; }
		for (int32 K = 0; K < 3; ++K)
		{
			UTexture* Old = nullptr;
			if (!Ground->GetTextureParameterValue(FMaterialParameterInfo(PastNames[K][1]), Old) || !Ground->GetTextureParameterValue(FMaterialParameterInfo(PastNames[K][0]), Past.Pictures[K])) { return FPast(); } // (an older material)
		}
		Ground->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Texels")), Past.Texels);
		Ground->GetScalarParameterValue(FMaterialParameterInfo(TEXT("CountryTexels")), Past.CountryTexels);
		return Past;
	}
	void GoOver(UMaterialInstanceDynamic* Ground, const FPast& Past)
	{
		if (!Ground || !Past.Pictures[0] || !Past.Pictures[1] || !Past.Pictures[2]) { return; }
		for (int32 K = 0; K < 3; ++K) { Ground->SetTextureParameterValue(PastNames[K][1], Past.Pictures[K]); }
		Ground->SetScalarParameterValue(TEXT("TexelsOld"), Past.Texels);
		Ground->SetScalarParameterValue(TEXT("CountryTexelsOld"), Past.CountryTexels);
		Ground->SetScalarParameterValue(TEXT("Blend"), 0.f);
		Fading().RemoveAll([Ground](const FFading& One) { return One.Ground == Ground; });
		Fading().Add({Ground, FPlatformTime::Seconds()});
	}
	void StepFading()
	{
		const double Now = FPlatformTime::Seconds();
		for (int32 I = Fading().Num() - 1; I >= 0; --I)
		{
			UMaterialInstanceDynamic* Ground = Fading()[I].Ground.Get();
			const float Share = static_cast<float>(FMath::Clamp((Now - Fading()[I].From) / .5, 0., 1.));
			if (Ground) { Ground->SetScalarParameterValue(TEXT("Blend"), FMath::SmoothStep(0.f, 1.f, Share)); }
			if (Ground && Share >= 1.f)
			{
				// (The old ones are let go.)
				for (const auto& Name : PastNames) { UTexture* New = nullptr; if (Ground->GetTextureParameterValue(FMaterialParameterInfo(Name[0]), New) && New) { Ground->SetTextureParameterValue(Name[1], New); } }
			}
			if (!Ground || Share >= 1.f) { Fading().RemoveAtSwap(I); }
		}
	}

	void Bind(UMaterialInstanceDynamic* Ground, const FPlanetPatch& Patch, const EPlanetArchetype World, const double RadiusM, const double GrassM, const double TreesM)
	{
		Ground->SetTextureParameterValue(TEXT("Country"), Picture(Patch.CountryMips, Patch.CountrySize));
		Ground->SetTextureParameterValue(TEXT("Layers"), Picture(Patch.LayerMips, Patch.CountrySize));
		static TMap<uint8, TArray<TPair<FName, UTexture*>>> Known;
		TArray<TPair<FName, UTexture*>>* Set = Known.Find(uint8(World));
		const bool bFirst = !Set;
		if (!Set)
		{
			Set = &Known.Add(uint8(World), Scans(World));
			for (const auto& One : *Set) { One.Value->AddToRoot(); }
		}
		for (const auto& One : *Set) { Ground->SetTextureParameterValue(One.Key, One.Value); }
		if (bFirst) { KeepWhole(Ground); }
		static const bool bRunning = FParse::Param(FCommandLine::Get(), TEXT("RunningWater")); // (rain running off the slopes and pools that grow)
		Ground->SetScalarParameterValue(TEXT("Running"), bRunning ? 1.f : 0.f);
		static const bool bWoods = FParse::Param(FCommandLine::Get(), TEXT("OpenWoods")); // (humus, needles and moss under the trees, on whatever ground they stand)
		Ground->SetScalarParameterValue(TEXT("Humus"), bWoods ? 1.f : 0.f);
		Ground->SetScalarParameterValue(TEXT("CountryTexels"), float(Patch.CountrySize));
		Ground->SetScalarParameterValue(TEXT("Arid"), World == EPlanetArchetype::Desert ? 1.f : 0.f);
		// The scans lie along the patch grid, a whole even number of tiles of about two metres to the finest patch.
		const planet::NodeId Node = planet::unpackNodeId(Patch.Key);
		const planet::NodeBounds Box = planet::nodeBounds(Node);
		const double FaceM = RadiusM * UE_DOUBLE_HALF_PI;
		const double Tiles = 65536. * FMath::Max(2., 2. * FMath::RoundToDouble(FaceM / 65536. / 3.8)); // to a face of the cube
		const double Here = Tiles * Box.size * .5;
		Ground->SetVectorParameterValue(TEXT("Grid"), FLinearColor(float(FMath::RoundToDouble((Box.u0 + 1.) * .5 * Tiles)), float(FMath::RoundToDouble((Box.v0 + 1.) * .5 * Tiles)), float(Here), 0.f));
		Ground->SetScalarParameterValue(TEXT("TileM"), float(FaceM / Tiles));
		Ground->SetScalarParameterValue(TEXT("GridW"), float(Patch.OriginCm.Size() * .01 - RadiusM));
		const planet::Vec3d Mid = planet::nodeCenterDirection(Node);
		const double Mu = Box.u0 + Box.size * .5, Mv = Box.v0 + Box.size * .5, Step = Box.size * .25;
		const auto Along = [&](const planet::Vec3d& To) { const planet::Vec3d D = To - Mid; return PlanetUnreal::Direction(planet::normalized(D - Mid * planet::dot(D, Mid))); };
		Ground->SetVectorParameterValue(TEXT("AxisU"), FLinearColor(Along(planet::faceUvToDirection(Node.face, Mu + Step, Mv))));
		Ground->SetVectorParameterValue(TEXT("AxisV"), FLinearColor(Along(planet::faceUvToDirection(Node.face, Mu, Mv + Step))));
		Ground->SetVectorParameterValue(TEXT("Reach"), FLinearColor(float(GrassM), float(TreesM), 0.f));
	}
}
