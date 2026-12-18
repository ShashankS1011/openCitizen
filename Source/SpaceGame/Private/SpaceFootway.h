#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace SpaceFootway
{
	// A bounded search for the patch of street between two entrances
	// when the sparse authored walk network doesn't connect them. X is
	// along the destination, Y across it and Z relative to the start.
	struct FPoint
	{
		double X, Y, Z;
	};

	struct FVisit
	{
		FPoint At;
		double Cost, Key;
		int Parent, Cell;
		bool operator<(const FVisit& Other) const
		{
			if (Key != Other.Key) return Key > Other.Key;
			if (Cost != Other.Cost) return Cost < Other.Cost;
			return Cell > Other.Cell;
		}
	};

	// Probe snaps a candidate to the street and checks the swept player's
	// headroom. Clear is more expensive and also samples footing along a
	// whole segment. The final polyline only contains verified segments.
	template<class FProbe, class FClear, class FExit>
	std::vector<FPoint> FindExit(double run, double rise, const FProbe& Probe, const FClear& Clear,
		const FExit& Exit, double stride, int maxVisits, int maxProbes)
	{
		if (!(run >= 60. && run <= 10800.) || std::abs(rise) > run * .51 ||
			maxVisits <= 0 || maxProbes <= 0) return {};

		if (!(stride >= 35. && stride <= 140.)) return {};
		const int columns = static_cast<int>(std::ceil(run / stride)) + 21;
		constexpr int Mid = 22;
		constexpr int Rows = 2 * Mid + 1;
		constexpr int Back = 10;
		FPoint goal{};
		const int first = Mid * columns + Back;
		std::vector<double> cost(static_cast<std::size_t>(columns * Rows), 1.e24);
		std::vector<FVisit> visits, queue;
		visits.reserve(maxVisits);
		queue.reserve(maxProbes);
		queue.push_back({{}, 0., run, -1, first});
		cost[first] = 0.;
		int attempts = 0;
		while (!queue.empty() && static_cast<int>(visits.size()) < maxVisits && attempts < maxProbes)
		{
			std::pop_heap(queue.begin(), queue.end());
			const FVisit current = queue.back();
			queue.pop_back();
			if (current.Cost > cost[current.Cell]) continue;
			const int parent = static_cast<int>(visits.size());
			visits.push_back(current);
			const FPoint here = current.At;
			const double remain = std::hypot(run - here.X, here.Y);
			if (Exit(here, remain, parent, goal))
			{
				std::vector<FPoint> path{goal};
				for (int i = parent; i > 0; i = visits[i].Parent)
				{
					if (visits[i].Parent > 0 && Clear(visits[visits[i].Parent].At, path.back())) continue;
					path.push_back(visits[i].At);
				}
				std::reverse(path.begin(), path.end());
				return path;
			}

			for (int dy = -1; dy <= 1; ++dy)
			{
				for (int dx = -1; dx <= 1; ++dx)
				{
					if (!(dx || dy)) continue;
					const int x = current.Cell % columns + dx, y = current.Cell / columns + dy;
					if (x < 0 || y < 0 || x >= columns || y >= Rows) continue;
					const int cell = y * columns + x;
					const double travel = current.Cost + stride * ((dx && dy) ? 1.41421356237 : 1.);
					if (travel + .01 >= cost[cell] || attempts >= maxProbes) continue;
					FPoint next{(x - Back) * stride, (y - Mid) * stride, here.Z};
					++attempts;
					if (!Probe(here, next)) continue;
					const double effort = travel + .49 * std::abs(next.Z - here.Z);
					if (effort + .01 >= cost[cell]) continue;
					const double estimate = 1.23 * std::hypot(run - next.X, next.Y);
					cost[cell] = effort;
					queue.push_back({next, effort, effort + estimate, parent, cell});
					std::push_heap(queue.begin(), queue.end());
				}
			}
		}
		return {};
	}

	template<class FProbe, class FClear>
	std::vector<FPoint> Find(double run, double rise, const FProbe& Probe, const FClear& Clear,
		int maxVisits = 246, int maxProbes = 660)
	{
		const double stride = std::clamp(run / 28., 67., 127.);
		const auto Exit = [&](FPoint here, double remain, int visit, FPoint& goal)
		{
			goal = {run, 0., rise};
			return (remain <= 2.2 * stride || (remain < 2900. && visit % 5 == 0)) && Clear(here, goal);
		};
		return FindExit(run, rise, Probe, Clear, Exit, stride, maxVisits, maxProbes);
	}

	// Most of the street is already in the walk graph. When an arcade
	// display hides the door, search just the last few metres of floor.
	// Try all nearby exits from the same search, including a side door
	// when the nearest one lies behind glass. Span.X aims at exit zero.
	template<class FProbe, class FClear>
	std::vector<FPoint> Connect(const std::vector<FPoint>& Exits, int& Pick,
		const FProbe& Probe, const FClear& Clear, int Budget = 280)
	{
		Pick = -1;
		if (Exits.empty()) return {};
		const auto Exit = [&](FPoint here, double remain, int visit, FPoint& goal)
		{
			if (visit == 0 || (remain > 114. && visit % 4 != 1)) return false;
			for (int i = 0; i < static_cast<int>(Exits.size()); ++i)
			{
				if (Clear(here, Exits[i]))
				{
					Pick = i;
					goal = Exits[i];
					return true;
				}
			}
			return false;
		};
		return FindExit(Exits[0].X, Exits[0].Z, Probe, Clear, Exit, 49., 112, Budget);
	}
}

