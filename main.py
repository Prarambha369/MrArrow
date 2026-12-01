"""MrArrow entry point. Run `python main.py` on desktop; pygbag also starts the game from here."""

import asyncio

import pygame  # noqa: F401  pygbag reads this file's imports to decide which packages to load

from mrarrow.game import main

asyncio.run(main())
