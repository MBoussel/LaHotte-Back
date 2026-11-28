"""Réinitialisation ponctuelle et interactive du mot de passe d'un utilisateur.

À exécuter uniquement depuis un environnement backend de confiance, avec
DATABASE_URL configurée. Aucun mot de passe n'est accepté en argument ou affiché.
"""
import argparse
from getpass import getpass

from sqlalchemy import and_

from app.core.security import get_password_hash, verify_password
from app.database import SessionLocal
from app.models.user import User


def main() -> int:
    parser = argparse.ArgumentParser(description="Réinitialiser le mot de passe d'un compte LaHotte.")
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    confirmation = input(
        f"Pour confirmer, saisir exactement : {args.user_id}:{args.email}\n> "
    ).strip()
    if confirmation != f"{args.user_id}:{args.email}":
        print("Confirmation incorrecte. Aucune modification effectuée.")
        return 1

    password = getpass("Nouveau mot de passe (12 caractères minimum) : ")
    password_confirmation = getpass("Confirmer le nouveau mot de passe : ")
    if password != password_confirmation:
        print("Les mots de passe ne correspondent pas. Aucune modification effectuée.")
        return 1
    if len(password) < 12:
        print("Mot de passe trop court (12 caractères minimum). Aucune modification effectuée.")
        return 1
    if len(password.encode("utf-8")) > 72:
        print("Mot de passe trop long pour bcrypt (72 octets maximum). Aucune modification effectuée.")
        return 1

    db = SessionLocal()
    try:
        user = (
            db.query(User)
            .filter(and_(User.id == args.user_id, User.email == args.email))
            .with_for_update()
            .one_or_none()
        )
        if user is None:
            print("Aucun compte ne correspond exactement à cet ID et à cet e-mail.")
            return 1
        if not user.is_active:
            print("Le compte est inactif. Aucune modification effectuée.")
            return 1

        new_hash = get_password_hash(password)
        # Vérifier le hash avant le commit : toute erreur laisse la base inchangée.
        if not verify_password(password, new_hash):
            raise RuntimeError("La vérification du nouveau mot de passe a échoué.")

        user.hashed_password = new_hash
        db.commit()

        print(f"Mot de passe réinitialisé et vérifié pour le compte ID {user.id}.")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        password = ""
        password_confirmation = ""


if __name__ == "__main__":
    raise SystemExit(main())
