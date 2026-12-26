# Branch coverage

Isolated Xvfb run with GJS and coverage.py including Python subprocesses. Installed isolated launchers use system Python. This measures exercised code paths, without native compositor coverage.

~~~
Name                           Stmts   Miss Branch BrPart  Cover   Missing
--------------------------------------------------------------------------
src/daytrace/__init__.py           1      0      0      0   100%
src/daytrace/__main__.py           2      0      0      0   100%
src/daytrace/admin.py             78      4     14      1    95%   30-32, 131
src/daytrace/agents.py           107     21     32      7    78%   34, 78-82, 96->98, 102->107, 105-106, 112, 126->exit, 129-131, 138-142, 147-148, 159-160, 165-166
src/daytrace/analytics.py        180      7     68      6    93%   94-95, 96->90, 102->90, 140->143, 230, 241-244
src/daytrace/cli.py              118     24     28      5    76%   29-30, 131-135, 170-172, 174-176, 178-185, 190-196, 202-204
src/daytrace/core.py              50      0      8      0   100%
src/daytrace/daemon.py           191     21     72     11    88%   40-43, 81, 83, 85, 92, 98, 143, 147-148, 161, 163, 174, 180-181, 195-196, 203, 243-244
src/daytrace/devices.py           48      2     12      3    92%   24->26, 46->exit, 51, 57
src/daytrace/goals.py             40      1     20      2    95%   27, 41->40
src/daytrace/integrations.py      78      7     16      1    91%   57, 66, 100-101, 118-120
src/daytrace/ipc.py               35      5     12      5    79%   22, 28, 33, 36, 49
src/daytrace/preferences.py       26      3      8      3    82%   8, 14, 25
src/daytrace/privacy.py           78      6     26      3    89%   71, 78->72, 113-116, 118
src/daytrace/projects.py          44      3     16      3    90%   13, 56, 73
src/daytrace/storage.py          158      0     52      3    99%   161->166, 196->198, 214->233
src/daytrace/timeline.py          28      0     10      0   100%
src/daytrace/transfer.py          81     14     28      3    77%   75-87, 90, 106, 115->123
src/daytrace/ui/__init__.py        0      0      0      0   100%
src/daytrace/ui/app.py           593    127    196     23    78%   64, 68-69, 76, 157, 167-179, 182, 201-202, 210-249, 252-255, 269, 304-306, 310-330, 381->390, 457-470, 491, 597-600, 613-615, 637-642, 714-715, 727-733, 755, 761, 763, 771, 780, 802, 806-811, 837, 862->861, 898-899, 918->920, 976, 986->988, 1036-1038, 1058-1059, 1078-1099, 1135-1142
src/daytrace/ui/demo.py           27      0      8      0   100%
src/daytrace/ui/widgets.py       136     23     46      1    82%   132, 138-142, 151, 169-191
--------------------------------------------------------------------------
TOTAL                           2099    268    672     80    85%
~~~
