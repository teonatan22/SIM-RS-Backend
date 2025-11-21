from django.contrib.auth import get_user_model
from rest_framework import serializers

from patients.models import PatientProfile

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "phone_number",
            "national_id",
            "date_of_birth",
            "gender",
            "is_verified",
            "requires_support_activation",
        )
        read_only_fields = ("id", "is_verified", "requires_support_activation")


class PatientRegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150, allow_blank=True, required=False)
    last_name = serializers.CharField(max_length=150, allow_blank=True, required=False)
    phone_number = serializers.CharField(max_length=20, allow_blank=True, required=False)
    national_id = serializers.CharField(max_length=32, allow_blank=True, required=False)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=User.Gender.choices, required=False, default=User.Gender.UNDISCLOSED)

    def validate_email(self, value: str):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email sudah terdaftar.")
        return value

    def validate_username(self, value: str):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username sudah digunakan.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        gender = validated_data.pop("gender", User.Gender.UNDISCLOSED)
        date_of_birth = validated_data.pop("date_of_birth", None)
        user = User.objects.create_user(
            **validated_data,
            gender=gender,
            date_of_birth=date_of_birth,
            role=User.Roles.PATIENT,
            is_verified=True,
            requires_support_activation=False,
        )
        user.set_password(password)
        user.save()
        PatientProfile.objects.create(user=user)
        return user


class AdminUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    generated_password = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "phone_number",
            "national_id",
            "date_of_birth",
            "gender",
            "is_active",
            "password",
            "generated_password",
        )
        read_only_fields = ("id", "generated_password")

    def validate_email(self, value: str):
        # Exclude current instance if updating
        queryset = User.objects.filter(email=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Email sudah terdaftar.")
        return value

    def validate_username(self, value: str):
        # Exclude current instance if updating
        queryset = User.objects.filter(username=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Username sudah digunakan.")
        return value

    def validate_role(self, value):
        if value == User.Roles.PATIENT:
            raise serializers.ValidationError("Role pasien tidak dapat dibuat dari panel super admin.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", None) or User.objects.make_random_password(length=10)
        user = User.objects.create_user(
            **validated_data,
        )
        user.set_password(password)
        user.save()
        self.generated_password = password
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        self.generated_password = password
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        generated_password = getattr(self, "generated_password", None)
        if generated_password:
            data["generated_password"] = generated_password
        return data

