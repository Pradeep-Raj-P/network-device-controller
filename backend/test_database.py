
from app.database.connection import engine, Base

# Import all models
from app.models import (
    Device,
    DeviceConfig,
    DeviceHealth,
    DeviceStatusHistory
)

def create_tables():
    Base.metadata.create_all(bind=engine)

    print("Database connected successfully!")
    print("All database tables created successfully!")

    print("\nTables created:")
    for table_name in Base.metadata.tables:
        print("-", table_name)


if __name__ == "__main__":
    create_tables()
