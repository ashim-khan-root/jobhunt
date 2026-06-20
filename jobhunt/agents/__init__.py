"""Agent modules for JobHunt AI."""
from .profile_manager import ProfileManagerAgent
from .job_scanner import JobScannerAgent
from .job_evaluator import JobEvaluatorAgent
from .resume_tailor import ResumeTailorAgent
from .cover_letter_writer import CoverLetterWriterAgent
from .application_handler import ApplicationHandlerAgent
from .networker import NetworkerAgent
from .interview_coach import InterviewCoachAgent
from .tracker import TrackerAgent

AGENTS = {
    "profile_manager": ProfileManagerAgent,
    "job_scanner": JobScannerAgent,
    "job_evaluator": JobEvaluatorAgent,
    "resume_tailor": ResumeTailorAgent,
    "cover_letter_writer": CoverLetterWriterAgent,
    "application_handler": ApplicationHandlerAgent,
    "networker": NetworkerAgent,
    "interview_coach": InterviewCoachAgent,
    "tracker": TrackerAgent,
}
