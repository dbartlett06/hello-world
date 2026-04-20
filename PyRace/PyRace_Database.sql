USE master;
GO

IF DB_ID('PyRaceDB') IS NULL
BEGIN
    CREATE DATABASE PyRaceDB;
END
GO

USE PyRaceDB;
GO

IF OBJECT_ID('dbo.vBestTimes', 'V') IS NOT NULL
    DROP VIEW dbo.vBestTimes;
GO

IF OBJECT_ID('dbo.RaceResults', 'U') IS NOT NULL
    DROP TABLE dbo.RaceResults;
GO

IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL
    DROP TABLE dbo.Users;
GO

CREATE TABLE dbo.Users (
    UserID INT IDENTITY(1,1) PRIMARY KEY,
    Username NVARCHAR(50) NOT NULL UNIQUE,
    PasswordHash VARBINARY(32) NOT NULL,
    Salt VARBINARY(16) NOT NULL,
    CreatedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

CREATE TABLE dbo.RaceResults (
    ResultID INT IDENTITY(1,1) PRIMARY KEY,
    UserID INT NOT NULL,
    MapName NVARCHAR(20) NOT NULL,
    FinishTime FLOAT NOT NULL,
    PlayedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT FK_RaceResults_Users
        FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
    CONSTRAINT CK_RaceResults_MapName
        CHECK (MapName IN ('map1', 'map2', 'map3')),
    CONSTRAINT CK_RaceResults_FinishTime
        CHECK (FinishTime > 0)
);
GO

CREATE VIEW dbo.vBestTimes AS
SELECT
    u.Username,
    r.MapName,
    MIN(r.FinishTime) AS BestTime
FROM dbo.Users u
INNER JOIN dbo.RaceResults r
    ON u.UserID = r.UserID
GROUP BY u.Username, r.MapName;
GO