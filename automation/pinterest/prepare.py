"""Generate a local review queue; never publishes or uses credentials."""
import csv
import datetime
import pathlib
import argparse

CAMPAIGNS = [
    ("Royal Berry", "Burgundy outfit ideas for petite women", "burgundy outfits; petite fashion", "collage", "Try a cropped burgundy jacket with high-rise trousers."),
    ("Extra Dressed", "Elevated everyday outfits for petite women", "petite street style; elevated outfits", "static", "Balance statement accessories with a defined waist."),
    ("Plaid Struck", "How to style plaid on a petite frame", "petite plaid outfits; plaid blazer", "video", "Try a fitted plaid blazer with a streamlined base."),
    ("Evergreen", "Petite capsule wardrobe essentials", "petite capsule wardrobe; petite basics", "collage", "Build versatile outfits around well-fitting basics."),
]
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default=datetime.date.today().isoformat())
    p.add_argument("--output", default="pinterest-review.csv")
    args = p.parse_args()
    start = datetime.date.fromisoformat(args.start)
    with pathlib.Path(args.output).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date","campaign","title","keyword_hypotheses","format","description","destination_url","affiliate_disclosure","status"])
        for i, (campaign,title,keywords,fmt,tip) in enumerate(CAMPAIGNS):
            w.writerow([start+datetime.timedelta(days=i*2),campaign,title,keywords,fmt,tip+" Save this idea for your next outfit.","","","needs_review"])
if __name__ == "__main__":
    main()
