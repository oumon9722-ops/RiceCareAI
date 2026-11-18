"""Database setup and seeding script for RiceCare AI.
Run this script to initialize the 5 tables and seed initial disease knowledge,
test accounts, user preferences, and model evaluation metrics.
"""
from database import init_db, seed_default_data, get_all_diseases, get_db

def main():
    print("🌾 Initializing RiceCare AI Database...")
    init_db()
    print("🌱 Seeding default bilingual disease data, accounts, settings, and metrics...")
    seed_default_data()

    diseases = get_all_diseases()
    print(f"✅ Successfully initialized and verified {len(diseases)} rice classes:")
    for d in diseases:
        print(f"   [{d['id']}] {d['name_en']} / {d['name_km']}")

    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, email, role FROM users;")
        users = c.fetchall()
        print(f"👤 Users ({len(users)}):")
        for u in users:
            print(f"   - {u['username']} ({u['role']}) <{u['email']}>")

        c.execute("SELECT model_name, accuracy, f1_score FROM model_evaluations;")
        evals = c.fetchall()
        print(f"📊 Model Evaluations ({len(evals)}):")
        for ev in evals:
            print(f"   - {ev['model_name']}: Acc={ev['accuracy']*100:.2f}%, F1={ev['f1_score']:.4f}")

    print("\n🎉 Database setup complete! Database file: ricecare.db")

if __name__ == "__main__":
    main()
