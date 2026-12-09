from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("myapp", "0003_adminprofile"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="studentprofile",
            name="pin_hash",
        ),
        migrations.AlterField(
            model_name="attendancerecord",
            name="method",
            field=models.CharField(
                choices=[
                    ("face_reg", "Face photo and registration number"),
                    ("id_pin", "Legacy student ID and PIN"),
                    ("manual", "Lecturer correction"),
                ],
                max_length=10,
            ),
        ),
    ]
