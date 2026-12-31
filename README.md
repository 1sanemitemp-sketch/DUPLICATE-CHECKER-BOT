# Channel Duplicate Checker Bot

Compares two Telegram channels by file name and reports extra, missing and duplicate files.
It does not download or delete anything.

## Deploy on Railway
1. Upload these files to a GitHub repo and deploy it on Railway.
2. Set variables: `API_ID`, `API_HASH` (my.telegram.org), `BOT_TOKEN` (@BotFather), `OWNER_ID` (your numeric Telegram ID).

## Use
1. Add the bot as admin in both channels.
2. Send `/start`.
3. Forward the last post of the source channel, then the last post of your channel.
4. Read `report.txt`.
