# Branch coverage

Isolated Xvfb run with GJS and coverage.py including Python subprocesses. Installed isolated launchers use system Python. This measures exercised code paths, without native compositor coverage.

~~~
Name                          Stmts   Miss Branch BrPart  Cover   Missing
-------------------------------------------------------------------------
src/daytrace/__init__.py          1      0      0      0   100%
src/daytrace/__main__.py          2      0      0      0   100%
src/daytrace/agents.py          105     21     32      7    78%   20, 62-66, 80->82, 86->91, 89-90, 96, 110->exit, 113-115, 122-126, 131-132, 143-144, 149-150
src/daytrace/analytics.py        97      0     28      0   100%
src/daytrace/cli.py              76     18     14      3    72%   27-28, 83-85, 87-94, 99-105, 111-113
src/daytrace/core.py             35      0      4      0   100%
src/daytrace/daemon.py          161     24     56     14    82%   42, 44, 46, 48, 50-51, 53, 57, 92, 102, 106-107, 120, 122, 125-136, 139-140, 152, 158->exit, 190-191
src/daytrace/ipc.py              27      2      6      2    88%   22, 28
src/daytrace/preferences.py      24      6      8      3    66%   8, 11-14, 25
src/daytrace/privacy.py          78      6     26      3    89%   69, 76->70, 111-114, 116
src/daytrace/projects.py         19      0      8      0   100%
src/daytrace/storage.py         134      0     38      3    98%   128->133, 163->165, 181->198
src/daytrace/transfer.py         68     28     24      2    54%   49->51, 56->58, 67-102
src/daytrace/ui/__init__.py       0      0      0      0   100%
src/daytrace/ui/app.py          391     87    132     21    76%   109-121, 124, 132, 134->exit, 142-157, 169-172, 199, 203-204, 213, 217-237, 257->266, 282, 287, 345, 394-395, 399->419, 401, 439-443, 450-451, 464, 470, 472, 480, 489, 511, 515-517, 530, 606-608, 628-629, 648-669, 704-711
src/daytrace/ui/demo.py          27      0      8      0   100%
src/daytrace/ui/widgets.py      120     17     44      3    84%   14, 96, 118-133, 139-143, 152
-------------------------------------------------------------------------
TOTAL                          1365    209    428     61    82%
~~~
