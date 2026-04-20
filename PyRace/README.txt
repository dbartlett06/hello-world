PyRace asset-folder package

How to run
1. Keep the assets folder beside Client.py and Server.py.
2. Install dependencies: pygame and pypyodbc.
3. Update SQL Server settings in Connect_To_Database.py if needed.
4. Run Server.py first.
5. Run Client.py.

Folder note
- All images are now loaded from the assets folder using paths based on each Python file location.
- That means you can launch the game from this folder or from another working directory without missing-file errors.
