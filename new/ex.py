# Optimized Multi-Box Swap Puzzle Solver
# Includes: time/node limits, compressed state, BFS/DFS/IDS/A*/IDA*, experiment runner, performance plotting

import time
import heapq
import itertools
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. CONFIGURATION
# ============================================================
TIME_LIMIT = 5.0          # seconds
MAX_NODES  = 200_000      # max node expansions per search

# ============================================================
# 2. STATE REPRESENTATION (compressed)
# ============================================================
# Only store (player_pos, box_positions) instead of full grid
# box_positions: tuple of (x,y,label)

WALL = 1
EMPTY = 0
PLAYER = 5

MOVES = {
    "UP": (0,-1),
    "DOWN": (0,1),
    "LEFT": (-1,0),
    "RIGHT": (1,0)
}

# ============================================================
# 3. MAP HANDLING
# ============================================================
def parse_map(grid):
    player = None
    boxes = []
    walls = set()
    H = len(grid)
    W = len(grid[0])
    for y in range(H):
        for x in range(W):
            v = grid[y][x]
            if v == PLAYER:
                player = (x,y)
            elif v == WALL:
                walls.add((x,y))
            elif v >= 2:
                boxes.append((x,y,v))
    boxes = tuple(sorted(boxes, key=lambda b:b[2]))
    return W,H,player,boxes,walls

# ============================================================
# 4. COMPRESSED STATE OPERATIONS
# ============================================================
def make_state(player, boxes):
    return (player, boxes)

# swap player with box if exists

def move_state(state, walls, W, H, move):
    (px,py), boxes = state
    dx,dy = MOVES[move]
    nx,ny = px+dx, py+dy
    if nx<0 or nx>=W or ny<0 or ny>=H: return None
    if (nx,ny) in walls: return None

    # check if stepping onto a box
    new_boxes = list(boxes)
    hit = None
    for i,(bx,by,label) in enumerate(new_boxes):
        if (bx,by)==(nx,ny):
            hit = i
            break
    if hit is None:
        # move player only
        return make_state((nx,ny), boxes)
    else:
        # swap player <-> box
        new_boxes[hit] = (px,py,new_boxes[hit][2])
        new_boxes = tuple(sorted(new_boxes, key=lambda b:b[2]))
        return make_state((nx,ny), new_boxes)

# ============================================================
# 5. GOAL CHECK
# ============================================================
def is_goal(state, goal_boxes):
    _,boxes = state
    return boxes == goal_boxes

# ============================================================
# 6. HEURISTIC (manhattan sum)
# ============================================================
def heuristic(state, goal_boxes):
    _, boxes = state
    h = 0
    for (x1,y1,label),(x2,y2,_) in zip(boxes, goal_boxes):
        h += abs(x1-x2)+abs(y1-y2)
    return h

# ============================================================
# 7. SEARCH ALGORITHMS with limits
# ============================================================
def bfs(start, goal, walls, W, H):
    frontier = deque([start])
    visited = set([start])
    parent = {start: None}
    action = {start: None}

    expanded = 0
    t0 = time.time()

    while frontier:
        if time.time()-t0 > TIME_LIMIT: return None,expanded
        state = frontier.popleft()
        expanded += 1
        if expanded > MAX_NODES: return None,expanded

        if is_goal(state,goal):
            return reconstruct(state,parent,action), expanded

        for m in MOVES:
            nxt = move_state(state, walls, W, H, m)
            if nxt and nxt not in visited:
                visited.add(nxt)
                parent[nxt] = state
                action[nxt] = m
                frontier.append(nxt)
    return None,expanded

# reconstruct path

def reconstruct(state,parent,action):
    path = []
    while parent[state] is not None:
        path.append(action[state])
        state = parent[state]
    return list(reversed(path))

# ============================================================
# DFS (depth-limited)
# ============================================================
def dfs(start, goal, walls, W, H, depth_limit=200):
    t0 = time.time()
    expanded = 0
    best = None

    def _dfs(state, depth, visited):
        nonlocal best, expanded
        if time.time()-t0 > TIME_LIMIT: return False
        expanded += 1
        if expanded > MAX_NODES: return False

        if depth > depth_limit: return False
        if state in visited: return False
        visited.add(state)

        if is_goal(state, goal):
            best = []
            return True

        for m in MOVES:
            nxt = move_state(state,walls,W,H,m)
            if nxt:
                if _dfs(nxt, depth+1, visited):
                    best.insert(0,m)
                    return True
        return False

    visited=set()
    _dfs(start,0,visited)
    return best, expanded

# ============================================================
# IDS
# ============================================================
def ids(start, goal, walls, W, H, max_limit=50):
    for limit in range(max_limit+1):
        sol,expanded = dfs(start,goal,walls,W,H,depth_limit=limit)
        if sol: return sol,expanded
    return None, expanded

# ============================================================
# A*
# ============================================================
def astar(start, goal, walls, W, H):
    t0 = time.time()
    expanded = 0

    pq = []
    g = {start:0}
    heapq.heappush(pq,(heuristic(start,goal), start))
    parent={start:None}
    action={start:None}

    visited = set()

    while pq:
        if time.time()-t0 > TIME_LIMIT: return None,expanded
        f,state = heapq.heappop(pq)
        if state in visited: continue
        visited.add(state)

        expanded += 1
        if expanded>MAX_NODES: return None,expanded

        if is_goal(state,goal):
            return reconstruct(state,parent,action),expanded

        for m in MOVES:
            nxt = move_state(state,walls,W,H,m)
            if not nxt: continue
            new_g = g[state]+1
            if nxt not in g or new_g < g[nxt]:
                g[nxt] = new_g
                f2 = new_g + heuristic(nxt,goal)
                parent[nxt] = state
                action[nxt] = m
                heapq.heappush(pq,(f2,nxt))
    return None,expanded

# ============================================================
# 8. IDA* (memory-friendly)
# ============================================================
def ida_star(start, goal, walls, W, H):
    bound = heuristic(start,goal)
    t0 = time.time()

    while True:
        t = ida_search(start,goal,walls,W,H,0,bound,t0,[])
        if isinstance(t,list): return t  # solution
        if t == float('inf'): return None
        bound = t

# depth-first contour search

def ida_search(state,goal,walls,W,H,g,bound,t0,path):
    if time.time()-t0>TIME_LIMIT: return float('inf')
    f = g + heuristic(state,goal)
    if f>bound: return f
    if is_goal(state,goal): return list(path)

    mn = float('inf')
    for m in MOVES:
        nxt = move_state(state,walls,W,H,m)
        if not nxt: continue
        path.append(m)
        t = ida_search(nxt,goal,walls,W,H,g+1,bound,t0,path)
        if isinstance(t,list): return t
        if t<mn: mn=t
        path.pop()
    return mn

# ============================================================
# 9. EXPERIMENT / PERFORMANCE PLOT
# ============================================================
def run_experiment(levels, start_generator):
    results = {"BFS":[],"DFS":[],"IDS":[],"A*":[],"IDA*":[]}

    for n in levels:
        start_map,goal_map = start_generator(n)
        W,H,sp,sb,sw = parse_map(start_map)
        start = make_state(sp,sb)
        _,_,gp,gb,_ = parse_map(goal_map)
        goal = gb

        for name,func in [("BFS",bfs),("DFS",dfs),("IDS",ids),("A*",astar)]:
            sol,exp = func(start,goal,sw,W,H)
            results[name].append(exp)
        # IDA*
        sol = ida_star(start,goal,sw,W,H)
        # IDA* cannot track expansions easily; mark as None
        results["IDA*"].append(None)

    plot_results(levels,results)
    return results

# ============================================================
# 10. PLOTTING
# ============================================================
def plot_results(levels,results):
    for name,data in results.items():
        if any(d is not None for d in data):
            plt.plot(levels, [d if d is not None else 0 for d in data], label=name)
    plt.xlabel("Difficulty (box count)")
    plt.ylabel("Expanded nodes")
    plt.title("Search Algorithm Performance")
    plt.legend()
    plt.grid(True)
    plt.show()

# ============================================================
# 11. SAMPLE GENERATOR (USER MUST CUSTOMIZE)
# ============================================================
# This creates simple linear box arrangements for testing.
# Replace with your actual game initializer.

def sample_generator(n):
    # n boxes in a row
    W=6;H=6
    grid=[[0]*6 for _ in range(6)]
    for i in range(6):
        grid[0][i]=1
        grid[5][i]=1
        grid[i][0]=1
        grid[i][5]=1
    # player
    grid[4][1]=5
    # boxes
    for i in range(n):
        grid[3][1+i]=2+i  # labels 2,3,4,...
    start = [row[:] for row in grid]

    # goal: all boxes in column
    goal = [[0]*6 for _ in range(6)]
    for i in range(6):
        goal[0][i]=1;goal[5][i]=1;goal[i][0]=1;goal[i][5]=1
    goal[4][1]=5
    for i in range(n): goal[1+i][2]=2+i
    return start,goal

# ============================================================
# 12. MAIN (disabled by default)
# ============================================================
if __name__ == "__main__":
    levels=[3,4,5]
    run_experiment(levels, sample_generator)
