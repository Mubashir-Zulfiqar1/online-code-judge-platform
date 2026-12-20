export type Role = "student" | "teacher" | "admin";
export type Language = "python" | "cpp" | "java";
export type Difficulty = "Easy" | "Medium" | "Hard";
export interface User { id: number; name: string; email: string; role: Role; }
export interface Example { input: string; output: string; explanation?: string; }
export interface Problem {
  id: number; title: string; difficulty: Difficulty; tags: string[];
  acceptance: number; solved: number; description: string;
  inputFormat: string; outputFormat: string; constraints: string[];
  examples: Example[]; timeLimitMs: number; memoryLimitMb: number;
}
export interface Submission {
  id: number; problemId: number; problemTitle: string; userName: string;
  language: Language; verdict: string; score: number; runtimeMs: number;
  memoryKb: number; createdAt: string;
}
export const STARTER: Record<Language, string> = {
  python: `import sys\n\ndef solve():\n    data = sys.stdin.read().strip().split()\n    if not data:\n        return\n    # TODO: write your solution here\n    print(data[0])\n\nif __name__ == "__main__":\n    solve()\n`,
  cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    // TODO: write your solution here\n    return 0;\n}\n`,
  java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        // TODO: write your solution here\n    }\n}\n`,
};
export const DEMO_PROBLEMS: Problem[] = [
  { id:1,title:"Two Sum",difficulty:"Easy",tags:["Arrays","Hash Map"],acceptance:72.4,solved:1240,timeLimitMs:2000,memoryLimitMb:256,
    description:"Given an array of integers and a target value, find the indices of the two numbers that add up to the target. Exactly one solution exists and the same element may not be used twice.",
    inputFormat:"First line: n and target. Second line: n integers.",outputFormat:"Two space-separated indices (0-based).",
    constraints:["2 <= n <= 10^5","-10^9 <= a[i] <= 10^9"],examples:[{input:"4 9\n2 7 11 15",output:"0 1",explanation:"2 + 7 = 9"}] },
  { id:2,title:"Valid Parentheses",difficulty:"Easy",tags:["Stack","Strings"],acceptance:68.1,solved:980,timeLimitMs:1000,memoryLimitMb:128,
    description:"Given a string containing only (), [] and {}, determine whether the brackets are balanced and correctly nested.",
    inputFormat:"One line: the bracket string.",outputFormat:"YES if valid, otherwise NO.",
    constraints:["1 <= |s| <= 10^5"],examples:[{input:"()[]{}",output:"YES"},{input:"(]",output:"NO"}] },
  { id:3,title:"Longest Substring Without Repeating Characters",difficulty:"Medium",tags:["Sliding Window","Strings"],acceptance:54.9,solved:640,timeLimitMs:2000,memoryLimitMb:256,
    description:"Find the length of the longest substring without repeating characters.",
    inputFormat:"One line: string s.",outputFormat:"Length of the longest valid substring.",
    constraints:["0 <= |s| <= 10^5"],examples:[{input:"abcabcbb",output:"3",explanation:"abc"}] },
  { id:4,title:"Binary Search Tree Validation",difficulty:"Medium",tags:["Trees","DFS"],acceptance:51.2,solved:512,timeLimitMs:2000,memoryLimitMb:256,
    description:"Given the level-order traversal of a binary tree (null for missing nodes), decide whether it is a valid binary search tree.",
    inputFormat:"Space-separated level-order values.",outputFormat:"true or false.",
    constraints:["0 <= nodes <= 10^4"],examples:[{input:"2 1 3",output:"true"},{input:"5 1 4 null null 3 6",output:"false"}] },
  { id:5,title:"Shortest Path in a Grid",difficulty:"Hard",tags:["Graphs","BFS","DP"],acceptance:38.7,solved:289,timeLimitMs:3000,memoryLimitMb:512,
    description:"Find the minimum cost to travel from the top-left to the bottom-right cell of a weighted grid, moving in four directions.",
    inputFormat:"First line: rows cols. Then the grid.",outputFormat:"Minimum total cost.",
    constraints:["1 <= rows, cols <= 500"],examples:[{input:"2 2\n1 3\n2 1",output:"3"}] },
  { id:6,title:"Merge Intervals",difficulty:"Medium",tags:["Sorting","Arrays"],acceptance:59.3,solved:731,timeLimitMs:2000,memoryLimitMb:256,
    description:"Merge all overlapping intervals and return the non-overlapping intervals sorted by start time.",
    inputFormat:"First line n, then n lines: start end.",outputFormat:"Merged intervals, one per line.",
    constraints:["1 <= n <= 10^5"],examples:[{input:"3\n1 3\n2 6\n8 10",output:"1 6\n8 10"}] },
];
export const DEMO_SUBMISSIONS: Submission[] = [
  {id:101,problemId:1,problemTitle:"Two Sum",userName:"Demo Student",language:"python",verdict:"Accepted",score:100,runtimeMs:42,memoryKb:14208,createdAt:"2026-12-19 21:14"},
  {id:100,problemId:3,problemTitle:"Longest Substring Without Repeating Characters",userName:"Demo Student",language:"cpp",verdict:"Wrong Answer",score:60,runtimeMs:18,memoryKb:9216,createdAt:"2026-12-19 20:02"},
  {id:99,problemId:2,problemTitle:"Valid Parentheses",userName:"Demo Student",language:"java",verdict:"Accepted",score:100,runtimeMs:96,memoryKb:31232,createdAt:"2026-12-18 18:40"},
  {id:98,problemId:5,problemTitle:"Shortest Path in a Grid",userName:"A. Student",language:"cpp",verdict:"Time Limit Exceeded",score:40,runtimeMs:3000,memoryKb:65536,createdAt:"2026-12-18 17:11"},
];
export const DEMO_USERS: (User & { submissions: number; status: string })[] = [
  {id:1,name:"Demo Student",email:"student@demo.local",role:"student",submissions:24,status:"Active"},
  {id:2,name:"Demo Teacher",email:"teacher@demo.local",role:"teacher",submissions:0,status:"Active"},
  {id:3,name:"Demo Admin",email:"admin@demo.local",role:"admin",submissions:0,status:"Active"},
  {id:4,name:"A. Student",email:"a.student@demo.local",role:"student",submissions:11,status:"Active"},
];
export const DEMO_QUEUE = [
  {id:"job-8841",problem:"Two Sum",language:"python",status:"Running",waited:"2s"},
  {id:"job-8842",problem:"Merge Intervals",language:"cpp",status:"Queued",waited:"5s"},
  {id:"job-8843",problem:"Shortest Path in a Grid",language:"java",status:"Queued",waited:"9s"},
];
