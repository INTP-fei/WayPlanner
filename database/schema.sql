-- MySQL 8 schema exported from actual migrated models.
-- Select an EMPTY utf8mb4 database first. No business/user seed data included.
-- django_migrations metadata is included so migrate can recognize the imported final schema.

SET NAMES utf8mb4;

SET FOREIGN_KEY_CHECKS=0;

CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_comment` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `content` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `author_id` bigint NOT NULL,
  `parent_id` bigint DEFAULT NULL,
  `reply_to_id` bigint DEFAULT NULL,
  `spot_id` bigint DEFAULT NULL,
  `note_id` bigint DEFAULT NULL,
  `trip_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `core_comment_author_id_f7066c5e_fk_core_user_id` (`author_id`),
  KEY `core_comment_parent_id_1b4ed377_fk_core_comment_id` (`parent_id`),
  KEY `core_comment_reply_to_id_6baadb50_fk_core_user_id` (`reply_to_id`),
  KEY `core_comment_spot_id_cb5bc3e0_fk_core_scenicspot_id` (`spot_id`),
  KEY `core_comment_note_id_2fb803e4_fk_core_travelnote_id` (`note_id`),
  KEY `core_comment_trip_id_f9ac4738_fk_core_tripplan_id` (`trip_id`),
  CONSTRAINT `core_comment_author_id_f7066c5e_fk_core_user_id` FOREIGN KEY (`author_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `core_comment_note_id_2fb803e4_fk_core_travelnote_id` FOREIGN KEY (`note_id`) REFERENCES `core_travelnote` (`id`),
  CONSTRAINT `core_comment_parent_id_1b4ed377_fk_core_comment_id` FOREIGN KEY (`parent_id`) REFERENCES `core_comment` (`id`),
  CONSTRAINT `core_comment_reply_to_id_6baadb50_fk_core_user_id` FOREIGN KEY (`reply_to_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `core_comment_spot_id_cb5bc3e0_fk_core_scenicspot_id` FOREIGN KEY (`spot_id`) REFERENCES `core_scenicspot` (`id`),
  CONSTRAINT `core_comment_trip_id_f9ac4738_fk_core_tripplan_id` FOREIGN KEY (`trip_id`) REFERENCES `core_tripplan` (`id`),
  CONSTRAINT `comment_one_target` CHECK ((((`note_id` is not null) and (`spot_id` is null) and (`trip_id` is null)) or ((`note_id` is null) and (`spot_id` is not null) and (`trip_id` is null)) or ((`note_id` is null) and (`spot_id` is null) and (`trip_id` is not null))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_notification` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `type` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `message` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_path` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `recipient_id` bigint NOT NULL,
  `sender_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `core_notification_recipient_id_24a3d95c_fk_core_user_id` (`recipient_id`),
  KEY `core_notification_sender_id_7af58206_fk_core_user_id` (`sender_id`),
  CONSTRAINT `core_notification_recipient_id_24a3d95c_fk_core_user_id` FOREIGN KEY (`recipient_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `core_notification_sender_id_7af58206_fk_core_user_id` FOREIGN KEY (`sender_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_scenicspot` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `province` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `city` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `level` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `tags` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `rating` double NOT NULL,
  `reference_price` decimal(12,2) NOT NULL,
  `description` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `cover_image` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_spot_city` (`name`,`city`),
  CONSTRAINT `spot_price_positive` CHECK ((`reference_price` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_scenicspot_favorited_by` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `scenicspot_id` bigint NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_scenicspot_favorited_by_scenicspot_id_user_id_6057a97d_uniq` (`scenicspot_id`,`user_id`),
  KEY `core_scenicspot_favorited_by_user_id_cc8a4b73_fk_core_user_id` (`user_id`),
  CONSTRAINT `core_scenicspot_favo_scenicspot_id_550e4a8a_fk_core_scen` FOREIGN KEY (`scenicspot_id`) REFERENCES `core_scenicspot` (`id`),
  CONSTRAINT `core_scenicspot_favorited_by_user_id_cc8a4b73_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_travelnote` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `title` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cover_image` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `content` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `visibility` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `author_id` bigint NOT NULL,
  `spot_id` bigint DEFAULT NULL,
  `trip_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `core_travelnote_author_id_d1eb3c1c_fk_core_user_id` (`author_id`),
  KEY `core_travelnote_spot_id_effcd4aa_fk_core_scenicspot_id` (`spot_id`),
  KEY `core_travelnote_trip_id_023878a4_fk_core_tripplan_id` (`trip_id`),
  CONSTRAINT `core_travelnote_author_id_d1eb3c1c_fk_core_user_id` FOREIGN KEY (`author_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `core_travelnote_spot_id_effcd4aa_fk_core_scenicspot_id` FOREIGN KEY (`spot_id`) REFERENCES `core_scenicspot` (`id`),
  CONSTRAINT `core_travelnote_trip_id_023878a4_fk_core_tripplan_id` FOREIGN KEY (`trip_id`) REFERENCES `core_tripplan` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_travelnote_favorited_by` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `travelnote_id` bigint NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_travelnote_favorited_by_travelnote_id_user_id_a23fdb9a_uniq` (`travelnote_id`,`user_id`),
  KEY `core_travelnote_favorited_by_user_id_c8cbfea1_fk_core_user_id` (`user_id`),
  CONSTRAINT `core_travelnote_favo_travelnote_id_86234172_fk_core_trav` FOREIGN KEY (`travelnote_id`) REFERENCES `core_travelnote` (`id`),
  CONSTRAINT `core_travelnote_favorited_by_user_id_c8cbfea1_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_travelnote_liked_by` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `travelnote_id` bigint NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_travelnote_liked_by_travelnote_id_user_id_a9561d7f_uniq` (`travelnote_id`,`user_id`),
  KEY `core_travelnote_liked_by_user_id_7065149c_fk_core_user_id` (`user_id`),
  CONSTRAINT `core_travelnote_like_travelnote_id_e444abdd_fk_core_trav` FOREIGN KEY (`travelnote_id`) REFERENCES `core_travelnote` (`id`),
  CONSTRAINT `core_travelnote_liked_by_user_id_7065149c_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_tripitem` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `day_number` smallint unsigned NOT NULL,
  `sort_order` int unsigned NOT NULL,
  `custom_title` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `category` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
  `estimated_cost` decimal(12,2) NOT NULL,
  `note` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `spot_id` bigint DEFAULT NULL,
  `trip_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_tripitem_spot_id_dc1b90de_fk_core_scenicspot_id` (`spot_id`),
  KEY `core_tripitem_trip_id_8016407d_fk_core_tripplan_id` (`trip_id`),
  CONSTRAINT `core_tripitem_spot_id_dc1b90de_fk_core_scenicspot_id` FOREIGN KEY (`spot_id`) REFERENCES `core_scenicspot` (`id`),
  CONSTRAINT `core_tripitem_trip_id_8016407d_fk_core_tripplan_id` FOREIGN KEY (`trip_id`) REFERENCES `core_tripplan` (`id`),
  CONSTRAINT `core_tripitem_chk_1` CHECK ((`day_number` >= 0)),
  CONSTRAINT `core_tripitem_chk_2` CHECK ((`sort_order` >= 0)),
  CONSTRAINT `item_cost_positive` CHECK ((`estimated_cost` >= 0)),
  CONSTRAINT `item_day_positive` CHECK ((`day_number` >= 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_tripplan` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `title` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `days` smallint unsigned NOT NULL,
  `is_public` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `owner_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_tripplan_owner_id_ceb06627_fk_core_user_id` (`owner_id`),
  CONSTRAINT `core_tripplan_owner_id_ceb06627_fk_core_user_id` FOREIGN KEY (`owner_id`) REFERENCES `core_user` (`id`),
  CONSTRAINT `core_tripplan_chk_1` CHECK ((`days` >= 0)),
  CONSTRAINT `trip_days_range` CHECK (((`days` >= 1) and (`days` <= 30)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_tripplan_collaborators` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `tripplan_id` bigint NOT NULL,
  `user_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_tripplan_collaborators_tripplan_id_user_id_944abb01_uniq` (`tripplan_id`,`user_id`),
  KEY `core_tripplan_collaborators_user_id_f2d95077_fk_core_user_id` (`user_id`),
  CONSTRAINT `core_tripplan_collab_tripplan_id_969c58cc_fk_core_trip` FOREIGN KEY (`tripplan_id`) REFERENCES `core_tripplan` (`id`),
  CONSTRAINT `core_tripplan_collaborators_user_id_f2d95077_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_user` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `password` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `first_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(254) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `avatar` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `security_question` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `security_answer` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_user_groups_user_id_group_id_c82fcad1_uniq` (`user_id`,`group_id`),
  KEY `core_user_groups_group_id_fe8c697f_fk_auth_group_id` (`group_id`),
  CONSTRAINT `core_user_groups_group_id_fe8c697f_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `core_user_groups_user_id_70b4d9b8_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `core_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` bigint NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `core_user_user_permissions_user_id_permission_id_73ea0daa_uniq` (`user_id`,`permission_id`),
  KEY `core_user_user_permi_permission_id_35ccf601_fk_auth_perm` (`permission_id`),
  CONSTRAINT `core_user_user_permi_permission_id_35ccf601_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `core_user_user_permissions_user_id_085123d3_fk_core_user_id` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `model` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_session` (
  `session_key` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `session_data` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `token_blacklist_blacklistedtoken` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `blacklisted_at` datetime(6) NOT NULL,
  `token_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_id` (`token_id`),
  CONSTRAINT `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `token_blacklist_outstandingtoken` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `token` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime(6) DEFAULT NULL,
  `expires_at` datetime(6) NOT NULL,
  `user_id` bigint DEFAULT NULL,
  `jti` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq` (`jti`),
  KEY `token_blacklist_outs_user_id_83bc629a_fk_core_user` (`user_id`),
  CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_core_user` FOREIGN KEY (`user_id`) REFERENCES `core_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO django_migrations (app,name,applied) VALUES ('contenttypes','0001_initial','2026-11-28 07:35:14.624123');

INSERT INTO django_migrations (app,name,applied) VALUES ('contenttypes','0002_remove_content_type_name','2026-11-28 07:35:15.306082');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0001_initial','2026-11-28 07:35:16.676328');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0002_alter_permission_name_max_length','2026-11-28 07:35:16.924762');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0003_alter_user_email_max_length','2026-11-28 07:35:16.943891');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0004_alter_user_username_opts','2026-11-28 07:35:16.964012');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0005_alter_user_last_login_null','2026-11-28 07:35:16.986217');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0006_require_contenttypes_0002','2026-11-28 07:35:16.994105');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0007_alter_validators_add_error_messages','2026-11-28 07:35:17.017898');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0008_alter_user_username_max_length','2026-11-28 07:35:17.040436');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0009_alter_user_last_name_max_length','2026-11-28 07:35:17.067220');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0010_alter_group_name_max_length','2026-11-28 07:35:17.117826');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0011_update_proxy_permissions','2026-11-28 07:35:17.147714');

INSERT INTO django_migrations (app,name,applied) VALUES ('auth','0012_alter_user_first_name_max_length','2026-11-28 07:35:17.176146');

INSERT INTO django_migrations (app,name,applied) VALUES ('core','0001_initial','2026-11-28 07:35:30.883004');

INSERT INTO django_migrations (app,name,applied) VALUES ('sessions','0001_initial','2026-11-28 07:35:31.022689');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0001_initial','2026-11-28 07:35:31.988236');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0002_outstandingtoken_jti_hex','2026-11-28 07:35:32.329033');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0003_auto_20171017_2007','2026-11-28 07:35:32.439381');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0004_auto_20171017_2013','2026-11-28 07:35:33.041000');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0005_remove_outstandingtoken_jti','2026-11-28 07:35:33.414460');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0006_auto_20171017_2113','2026-11-28 07:35:33.638757');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0007_auto_20171017_2214','2026-11-28 07:35:35.141059');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0008_migrate_to_bigautofield','2026-11-28 07:35:36.162403');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0010_fix_migrate_to_bigautofield','2026-11-28 07:35:36.212238');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0011_linearizes_history','2026-11-28 07:35:36.215919');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0012_alter_outstandingtoken_user','2026-11-28 07:35:36.250517');

INSERT INTO django_migrations (app,name,applied) VALUES ('token_blacklist','0013_alter_blacklistedtoken_options_and_more','2026-11-28 07:35:36.291051');

SET FOREIGN_KEY_CHECKS=1;
