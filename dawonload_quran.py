import json
import urllib.request

BASE = "https://api.alquran.cloud/v1"

def get_data(url):
    print("Downloading:", url)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Deenly-Quran-App"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("code") != 200:
        raise Exception("Download failed: " + str(result))

    return result["data"]


print("Downloading Arabic Quran...")
arabic = get_data(BASE + "/quran/quran-uthmani")

print("Downloading English translation...")
english = get_data(BASE + "/quran/en.sahih")

print("Finding Pashto translation...")
editions = get_data(
    BASE + "/edition?format=text&language=ps&type=translation"
)

pashto = None
if editions:
    edition_id = editions[0]["identifier"]
    print("Using Pashto edition:", edition_id)
    pashto = get_data(BASE + "/quran/" + edition_id)
else:
    print("No Pashto translation found. Arabic and English will still be saved.")

result = {
    "arabic": [],
    "english": [],
    "pashto": [],
    "pashtoEdition": editions[0]["identifier"] if editions else None
}

for surah in arabic["surahs"]:
    number = surah["number"]

    en_surah = english["surahs"][number - 1]
    ps_surah = pashto["surahs"][number - 1] if pashto else None

    verses = []

    for i, ayah in enumerate(surah["ayahs"]):
        verses.append({
            "number": ayah["numberInSurah"],
            "arabic": ayah["text"],
            "english": en_surah["ayahs"][i]["text"],
            "pashto": ps_surah["ayahs"][i]["text"] if ps_surah else ""
        })

    result["arabic"].append({
        "number": number,
        "name": surah["name"],
        "englishName": surah["englishName"],
        "verses": verses
    })

with open("quran-data.json", "w", encoding="utf-8") as file:
    json.dump(result, file, ensure_ascii=False)

print("\nSUCCESS! Quran data saved as quran-data.json")