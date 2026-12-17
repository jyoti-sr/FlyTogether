from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("journeys", "0002_journey_share_flight_details_after_acceptance"),
    ]
    operations = [
        migrations.RunSQL(
            """
            CREATE TABLE IF NOT EXISTS connections_connectionrequest (
              id integer NOT NULL PRIMARY KEY AUTOINCREMENT,
              note text NOT NULL, status varchar(10) NOT NULL,
              created_at datetime NOT NULL, responded_at datetime NULL,
              journey_id bigint NOT NULL REFERENCES journeys_journey(id),
              requester_id integer NOT NULL REFERENCES auth_user(id)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_request_per_user_per_journey ON connections_connectionrequest (journey_id, requester_id);
            CREATE TABLE IF NOT EXISTS connections_conversation (
              id integer NOT NULL PRIMARY KEY AUTOINCREMENT,
              created_at datetime NOT NULL,
              connection_request_id bigint NOT NULL UNIQUE REFERENCES connections_connectionrequest(id)
            );
            CREATE TABLE IF NOT EXISTS connections_message (
              id integer NOT NULL PRIMARY KEY AUTOINCREMENT,
              body text NOT NULL, created_at datetime NOT NULL,
              conversation_id bigint NOT NULL REFERENCES connections_conversation(id),
              sender_id integer NOT NULL REFERENCES auth_user(id)
            );
            """,
            migrations.RunSQL.noop,
        ),
    ]
