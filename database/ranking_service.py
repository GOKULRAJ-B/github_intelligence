from database.db import SessionLocal
from database.models import (
    Repository,
    Contributor,
    Commit,
    PullRequest,
    DeveloperRanking,
)


class RankingService:
    

    def update_ranking(self, repository_name):
        print("update_ranking called")
        print("Repository:", repository_name)
        session = SessionLocal()

        try:

            repository = (
                session.query(Repository)
                .filter_by(name=repository_name)
                .first()
            )
            print("Repository object:", repository)
            if not repository:
                return

            contributors = (
                session.query(Contributor)
                .join(Commit, Commit.contributor_id == Contributor.id)
                .filter(Commit.repository_id == repository.id)
                .union(
                 session.query(Contributor)
                .join(PullRequest, PullRequest.contributor_id == Contributor.id)
                .filter(
                PullRequest.repository_id == repository.id,
                PullRequest.merged_at.isnot(None),
                )
                )
                .all()
            )

            for contributor in contributors:
                print("Contributor:", contributor.id, contributor.username)
                commit_count = (
                    session.query(Commit)
                    .filter(
                        Commit.repository_id == repository.id,
                        Commit.contributor_id == contributor.id,
                    )
                    .count()
                )
                print("Commit count:", commit_count)
                merged_prs = (
                    session.query(PullRequest)
                    .filter(
                        PullRequest.repository_id == repository.id,
                        PullRequest.contributor_id == contributor.id,
                        PullRequest.merged_at.isnot(None),
                    )
                    .count()
                )
                print("Merged PRs =", merged_prs)
                score = commit_count + (merged_prs * 5)

                ranking = (
                    session.query(DeveloperRanking)
                    .filter_by(
                        repository_id=repository.id,
                        contributor_id=contributor.id,
                    )
                    .first()
                )

                if ranking:

                    ranking.total_commits = commit_count
                    ranking.merged_prs = merged_prs
                    ranking.score = score

                else:

                    ranking = DeveloperRanking(
                        repository_id=repository.id,
                        contributor_id=contributor.id,
                        total_commits=commit_count,
                        merged_prs=merged_prs,
                        score=score,
                    )

                    session.add(ranking)

            session.commit()

            print("Developer rankings updated.")

        except Exception as e:

            session.rollback()
            print(e)
            raise

        finally:

            session.close()