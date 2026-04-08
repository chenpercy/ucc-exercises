from exercises.q1_scheduler import demo as q1_demo
from exercises.q2_tree_walk import demo as q2_demo
from exercises.q4_pattern_analysis import demo as q4_demo


def main() -> None:
    for _, demo in enumerate([q1_demo, q2_demo, q4_demo]):
        demo()
        print()


if __name__ == "__main__":
    main()
