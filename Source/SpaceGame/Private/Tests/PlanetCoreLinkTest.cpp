// Proves the planet core is compiled into the Unreal build and gives the same answers there
// as in the standalone tests (Tests/PlanetCore), which cover its behaviour in depth.
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "PlanetChunkMesh.h"
#include "PlanetQuadtree.h"
#include "PlanetScatter.h"
#include "PlanetTerrain.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlanetCoreLinkTest, "SpaceGame.PlanetCore.Link",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FPlanetCoreLinkTest::RunTest(const FString& Parameters)
{
    const planet::TerrainModel Terrain(planet::makeEarthlikeParams(50000.0, 42));

    const planet::Vec3d Direction = planet::normalized(planet::Vec3d(0.3, -0.5, 0.8));
    const double Height = Terrain.heightAt(Direction);
    TestTrue(TEXT("Height is inside the model's bounds"),
             Height >= Terrain.minHeightM() && Height <= Terrain.maxHeightM());
    TestEqual(TEXT("Height is repeatable"), Height, Terrain.heightAt(Direction));

    planet::LodParams Lod;
    Lod.radiusM = Terrain.radiusM();
    Lod.maxHeightM = Terrain.maxHeightM();
    std::vector<planet::NodeId> Leaves;
    planet::selectLeaves(Direction * (Terrain.radiusM() + 500.0), 0.0, Lod, Leaves);
    TestTrue(TEXT("Level of detail selects patches"), Leaves.size() > 20);

    planet::ChunkMesh Mesh;
    planet::buildChunkMesh(Terrain, Leaves[0], planet::ChunkMeshParams(), Mesh);
    TestEqual(TEXT("Chunk has a 33 x 33 surface grid"), Mesh.surfaceVertexCount, 33u * 33u);
    return true;
}

#endif
