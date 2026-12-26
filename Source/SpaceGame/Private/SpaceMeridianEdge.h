#pragma once

#include "SpacePlaceLayer.h"

// The edge of Port Meridian: lower houses, courts and little parks in the outer
// 350 m, and beyond them gardens, sheds, workshops and roads. A list of its own
// on top of the finished city (Places/meridian_next_edge_v1.json), made for one
// layout and for no other. It takes some placed pieces away, adds others and
// some ways to walk. The city's own files stay as they are, so the way back is
// to leave the list out: -PriorEdge.
namespace SpaceMeridianEdge
{
	/** Reads the list for this layout. Without one, or with -PriorEdge, nothing changes. */
	void Read(const FString& Directory, const TCHAR* Layout);
	/** Pieces of the layout (by their number there) that the edge takes away: their lamps go too. */
	const TSet<int32>& Gone();
	/** The last step, on the finished list of the place. */
	void Apply(const SpacePlaceLayer::FDoc& Report);
	/** The edge stands in this run, or its list is read and will be applied. */
	bool Stands();
}
