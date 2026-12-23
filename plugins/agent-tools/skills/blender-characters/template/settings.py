"""What this project decides about its characters. Everything else is in kit/, which stays as it is
so that it can be updated."""
from kit.project import Project

PROJECT = Project(
    root="../..",
    files="art/figures",
    exports="assets/figures",
    fps=60,
    front="+Z",
)
