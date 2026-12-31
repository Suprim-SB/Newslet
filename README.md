# Newslet
Newslet is a simple news collection software, that enables you to filter out news categories from a timeframe of your choice and get the required data. Helpful for Students in Debate, Media, and Literary. You can reroll the news you dont like and export the result to CSV <br>
There is also a optional ai mode which you can enable by giving a free gemini api key, which ranks your news even more acurately <br> <br>
<img width="1244" height="700" alt="Screenshot 2026-12-31 at 14-23-03 Newslet" src="https://github.com/user-attachments/assets/aa66c26d-2f15-4036-9e9f-e695866ac93d" />
<br>

# why i made it
so i made this cuz my Genral paper assignment needed news examples from a whole year, <br>
and obv what did i do?, i procrastinated , and now i had to get the news for like a entire year, that too 3 news per week 💀 <br>
there was no way i was doing that by hand, it wouda took me another whole year to finish it, and asking a chatbot mostly gives fake hallucinated news, or correct news but not the right time frame <br>
so i made this tool, which takes real articles straight from news apis, and scores them so it filters the useless news like daily games and celebrity news, and it gives me the top ones for the week i select <br>
pretty handy, since i can reroll, add a optional ai api to make scoring even better, and also export to csv

# How to use
You download the NewsletWindows.zip from releases tab (yeah sadly i only made the exe for windows, linux users would have to do slightly more work but its easy enough, ill tell how to below) <br>
Extract the zip, and there inside Newslet folder there is Newslet.exe <br>
Then you run the exe by double clicking, it should take you to a web interface, and then on the left you see the api box, just quickly grab a Api key from a news provider <br> 
*(the available ones are NYT, GNEWS and The guardian, but i recommend the guardian since its free option allows you to get the news from longer back ago, and ive tried it on that , and it works fine, so yeah use the guardian)*<br>
*the link to get the api key is in the web interface itself*<br>
then after that you select the date range, and how many news articles you want per week, and also the category of news like sports, or environment etc <br>
then you do the optional ai mode down below and get yourself a gemini api key and add that , this makes the scoring better <br>
then you click Find, and just wait until it gets you all the top news for the week <br>
you can reroll specific ones, or all , if you dont like what it gave you, and you then after your happy, export the list to use it for whatever you want <br>

**For linux users**
the usage is the same once you get to the web page  <br>
but to actually run it, downoald the NewsletLinux.zip from releases and extract it <br>
if you dont have Python 3 or streamlit <br>, just downoald those by:
*This is for debian/ubuntu* <br>
sudo apt update && sudo apt install -y python3 python3-pip python3-venv <br><br>
Then create and activate a virtual environment: <br>
python3 -m venv .venv <br>
source .venv/bin/activate <br>
Install streamlit <br>
pip install streamlit <br> <br> 
Then run the program by: <br>
python main.py <br> <br>
*if it didnt run, ask ai , since i dont really have a linux machine to test, i wrote the instruction based on what i know about linux, really sorry if this dosent work*
It should load you up to a webpage, and its the same as above

# What has been tested
Ive tested guardian, and it works properly, i tested with a real key and it gave proper news and the scoring also worked perfectly (both the keyword and the ai scoring) <br>
I havent tested the other two providers since NYT no longer supports new api key registrations (i kept it as a option for people who already might have the api key), and Gnews is just the last 30 days on the freeplan which is useless for what i needed it for, they are just there as a option, Guardian is recommended
I havent tested it on MacOs since i dont have a macbook, but it should work similarly (just a guess)
Also paid plans are untested since im broke to buy it

# How it works
you put in your news provider api key (for free Guardian is recommended), and a optional ai api key so you get better scoring than keyword based <br>
it basically takes dates as input, usually in seperations of weeks, and returns the selected number of news per week (3 seemed like a good number) <br> 
it either scores the news based on keywords (ive set that based on what i thought would be relevant), and penalises useless ones like celebrity news, or quizzes, or sponsers <br>
or if you gave a ai api key, it sends the news to the ai, and it returns the scored news <br>
the top 3 highest scored news are shown, and you can either reroll them individually or all at once if you dont like them <br>
and you can basically save the news you are happy with and use it anywhere you want, in reports, researches, general knowledge, essays and so on! <br>
*also the paid plan checkbox just removes the warning from Gnews, its not for anything else so just ignore it if ur using the other providers*

# tech stack
its written entirely in python, and uses streamlit for the gui 
was gonna use tkinter but thats just overly complex for no reason so i opted for streamlit 

# problems i had
the first problem is actually learning how to use api keys, and fetch for requests, although this was quick to learn, and also i used streamlit instead of smth like tkinter since i was familiar with streamlit (i made a few projects before), and tkinter is just complex for no reason (yeah i hate tkinter) <br>
Other than that it was pretty smooth sailing, it wasnt that complex tbh

# a few screenshots
heres a few screenshots of it working: <br> <br>
<img width="1248" height="691" alt="image-redacted(1)" src="https://github.com/user-attachments/assets/b849ef91-be68-4d22-8688-d201f1d1221d" />
<br>
<img width="1237" height="698" alt="image-redacted(2)" src="https://github.com/user-attachments/assets/08d7ad5c-f0f1-4fd1-b5c1-0cdd136c5474" />
<br>
<img width="1240" height="697" alt="image-redacted" src="https://github.com/user-attachments/assets/884b4de8-c5f4-4f97-aa55-5ff52974ebb6" />




# Ai usage
I used claude to teach me the stuff first of all, and also to debug <br>
it also helped me structure the program , and told me what helpers to make instead of writing everything again and again, which helped my code from turning messy or hard to read <br>
all the ideas, core logic, and main code is mine

