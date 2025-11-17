"""
Custom Ethiopian Date Converter

This module provides Ethiopian-Gregorian date conversion functionality without external dependencies.
The Ethiopian calendar has 13 months, 12 of 30 days and a 13th month of 5 or 6 days (leap year).
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, Union

logger = logging.getLogger(__name__)


class EthiopianDateConverter:
    """
    Ethiopian-Gregorian date conversion utility using custom algorithms.

    The Ethiopian calendar is based on the Coptic calendar and has the following characteristics:
    - 13 months: 12 months of 30 days + 1 month of 5-6 days
    - New Year starts on September 11 (or 12 in Gregorian leap years)
    - 7-8 years behind the Gregorian calendar

    Conversion algorithms based on known mathematical relationships between the calendars.
    """

    # Ethiopian month names in Amharic and English
    ETHIOPIAN_MONTHS = [
        ("መስከረም", "Meskerem"),
        ("ጥቅምት", "Tikimt"),
        ("ኅዳር", "Hidar"),
        ("ታኅሣሥ", "Tahsas"),
        ("ጥር", "Tir"),
        ("የካቲት", "Yekatit"),
        ("መጋቢት", "Megabit"),
        ("ሚያዝያ", "Miyazya"),
        ("ግንቦት", "Ginbot"),
        ("ሰኔ", "Sene"),
        ("ሐምሌ", "Hamle"),
        ("ነሐሴ", "Nehase"),
        ("ጳጉሜ", "Pagume"),
    ]

    # Ethiopian month lengths (days)
    MONTH_LENGTHS = [30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 5]  # Normal year
    LEAP_MONTH_LENGTHS = [
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        30,
        6,
    ]  # Leap year

    @staticmethod
    def is_gregorian_leap_year(year: int) -> bool:
        """
        Check if a Gregorian year is a leap year.

        Args:
            year: Gregorian year

        Returns:
            True if leap year, False otherwise
        """
        return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)

    @staticmethod
    def is_ethiopian_leap_year(year: int) -> bool:
        """
        Check if an Ethiopian year is a leap year.

        Ethiopian leap years occur every 4 years, similar to Julian calendar.

        Args:
            year: Ethiopian year

        Returns:
            True if leap year, False otherwise
        """
        return year % 4 == 3  # Ethiopian leap year pattern

    @staticmethod
    def gregorian_to_ethiopian(
        gregorian_date: Optional[Union[datetime, str]] = None,
    ) -> Tuple[int, int, int]:
        """
        Convert Gregorian date to Ethiopian date.

        Algorithm based on the fact that Ethiopian New Year is on September 11/12
        and the calendar is approximately 7-8 years behind.

        Args:
            gregorian_date: Gregorian date as datetime or string (YYYY-MM-DD)

        Returns:
            Tuple of (ethiopian_year, ethiopian_month, ethiopian_day)

        Raises:
            ValueError: If date string format is invalid
        """
        try:
            # Handle input parsing
            if gregorian_date is None:
                gregorian_date = datetime.now()
            elif isinstance(gregorian_date, str):
                try:
                    gregorian_date = datetime.strptime(gregorian_date, "%Y-%m-%d")
                except ValueError:
                    raise ValueError(
                        f"Invalid date format: {gregorian_date}. Use YYYY-MM-DD"
                    )

            g_year = gregorian_date.year
            g_month = gregorian_date.month
            g_day = gregorian_date.day

            # Calculate Ethiopian year
            # Ethiopian New Year is on September 11 (or 12 in Gregorian leap years)
            if g_month < 9 or (g_month == 9 and g_day < 11):
                eth_year = g_year - 8
            else:
                eth_year = g_year - 7

            # Calculate days since Ethiopian New Year
            new_year_day = 11
            if EthiopianDateConverter.is_gregorian_leap_year(g_year):
                new_year_day = 12

            # Create Gregorian date for Ethiopian New Year
            if g_month < 9 or (g_month == 9 and g_day < new_year_day):
                # Before Ethiopian New Year - use previous Gregorian year's New Year
                new_year_gregorian = datetime(g_year - 1, 9, new_year_day)
            else:
                # After Ethiopian New Year - use current Gregorian year's New Year
                new_year_gregorian = datetime(g_year, 9, new_year_day)

            # Calculate days difference
            days_diff = (gregorian_date - new_year_gregorian).days

            # Handle case where date is before Ethiopian New Year
            if days_diff < 0:
                # This should not happen with our logic above, but handle just in case
                eth_year -= 1
                # Recalculate with previous year's New Year
                prev_new_year_day = 11
                if EthiopianDateConverter.is_gregorian_leap_year(g_year - 1):
                    prev_new_year_day = 12
                new_year_gregorian = datetime(g_year - 1, 9, prev_new_year_day)
                days_diff = (gregorian_date - new_year_gregorian).days

            # Convert days to Ethiopian month and day
            month_lengths = (
                EthiopianDateConverter.LEAP_MONTH_LENGTHS
                if EthiopianDateConverter.is_ethiopian_leap_year(eth_year)
                else EthiopianDateConverter.MONTH_LENGTHS
            )

            remaining_days = days_diff
            eth_month = 1
            eth_day = 1

            for month_len in month_lengths:
                if remaining_days < month_len:
                    eth_day = remaining_days + 1
                    break
                else:
                    remaining_days -= month_len
                    eth_month += 1

            return eth_year, eth_month, eth_day

        except Exception as e:
            logger.error(f"Error converting Gregorian to Ethiopian date: {e}")
            raise

    @staticmethod
    def ethiopian_to_gregorian(eth_year: int, eth_month: int, eth_day: int) -> datetime:
        """
        Convert Ethiopian date to Gregorian date.

        Args:
            eth_year: Ethiopian year
            eth_month: Ethiopian month (1-13)
            eth_day: Ethiopian day (1-30 for months 1-12, 1-5/6 for month 13)

        Returns:
            Gregorian datetime object

        Raises:
            ValueError: If Ethiopian date parameters are invalid
        """
        try:
            # Validate Ethiopian date
            if not (1 <= eth_month <= 13):
                raise ValueError(
                    f"Ethiopian month must be between 1-13, got {eth_month}"
                )

            # Get month lengths for the Ethiopian year
            month_lengths = (
                EthiopianDateConverter.LEAP_MONTH_LENGTHS
                if EthiopianDateConverter.is_ethiopian_leap_year(eth_year)
                else EthiopianDateConverter.MONTH_LENGTHS
            )

            if not (1 <= eth_day <= month_lengths[eth_month - 1]):
                raise ValueError(
                    f"Invalid day {eth_day} for Ethiopian month {eth_month}"
                )

            # Calculate days since Ethiopian New Year
            days_since_new_year = 0
            for i in range(eth_month - 1):
                days_since_new_year += month_lengths[i]
            days_since_new_year += eth_day - 1

            # Calculate Gregorian year of Ethiopian New Year
            # Ethiopian New Year falls in Gregorian September of year (eth_year + 7) or (eth_year + 8)
            greg_new_year_base = eth_year + 7

            # Determine the actual Gregorian year for Ethiopian New Year
            # We need to find which Gregorian September contains this Ethiopian year's New Year
            new_year_day = 11
            if EthiopianDateConverter.is_gregorian_leap_year(greg_new_year_base):
                new_year_day = 12

            # Create Gregorian date for Ethiopian New Year
            eth_new_year_greg = datetime(greg_new_year_base, 9, new_year_day)

            # Add the days to get the Gregorian date
            gregorian_date = eth_new_year_greg + timedelta(days=days_since_new_year)

            return gregorian_date

        except Exception as e:
            logger.error(f"Error converting Ethiopian to Gregorian date: {e}")
            raise

    @staticmethod
    def to_ethiopian(gregorian_date: Optional[Union[datetime, str]] = None) -> str:
        """
        Convert Gregorian date to Ethiopian date string.

        Args:
            gregorian_date: Gregorian date as datetime or string (YYYY-MM-DD)

        Returns:
            Ethiopian date string in format "DD/MM/YYYY" or "N/A" on error
        """
        try:
            eth_year, eth_month, eth_day = (
                EthiopianDateConverter.gregorian_to_ethiopian(gregorian_date)
            )
            return f"{eth_day:02d}/{eth_month:02d}/{eth_year:04d}"
        except Exception as e:
            logger.error(f"Error in to_ethiopian: {e}")
            return "N/A"

    @staticmethod
    def to_gregorian(eth_year: int, eth_month: int, eth_day: int) -> Optional[str]:
        """
        Convert Ethiopian date to Gregorian date string.

        Args:
            eth_year: Ethiopian year
            eth_month: Ethiopian month (1-13)
            eth_day: Ethiopian day

        Returns:
            Gregorian date string in format "YYYY-MM-DD" or None on error
        """
        try:
            gregorian_date = EthiopianDateConverter.ethiopian_to_gregorian(
                eth_year, eth_month, eth_day
            )
            return gregorian_date.strftime("%Y-%m-%d")
        except Exception as e:
            logger.error(f"Error in to_gregorian: {e}")
            return None

    @staticmethod
    def get_current_ethiopian_date() -> str:
        """
        Get current date in Ethiopian calendar.

        Returns:
            Current Ethiopian date string in format "DD/MM/YYYY"
        """
        return EthiopianDateConverter.to_ethiopian(datetime.now())

    @staticmethod
    def get_ethiopian_month_name(month: int, in_amharic: bool = True) -> str:
        """
        Get Ethiopian month name.

        Args:
            month: Ethiopian month (1-13)
            in_amharic: If True, return Amharic name, else English

        Returns:
            Month name string

        Raises:
            ValueError: If month is not between 1-13
        """
        if not 1 <= month <= 13:
            raise ValueError(f"Ethiopian month must be between 1-13, got {month}")

        amharic_name, english_name = EthiopianDateConverter.ETHIOPIAN_MONTHS[month - 1]
        return amharic_name if in_amharic else english_name

    @staticmethod
    def get_ethiopian_date_parts(
        gregorian_date: Optional[Union[datetime, str]] = None,
    ) -> dict:
        """
        Get detailed Ethiopian date information.

        Args:
            gregorian_date: Gregorian date as datetime or string

        Returns:
            Dictionary with detailed Ethiopian date information
        """
        try:
            eth_year, eth_month, eth_day = (
                EthiopianDateConverter.gregorian_to_ethiopian(gregorian_date)
            )

            return {
                "year": eth_year,
                "month": eth_month,
                "day": eth_day,
                "month_name_amharic": EthiopianDateConverter.get_ethiopian_month_name(
                    eth_month, True
                ),
                "month_name_english": EthiopianDateConverter.get_ethiopian_month_name(
                    eth_month, False
                ),
                "is_leap_year": EthiopianDateConverter.is_ethiopian_leap_year(eth_year),
                "days_in_year": 366
                if EthiopianDateConverter.is_ethiopian_leap_year(eth_year)
                else 365,
                "string_format": f"{eth_day:02d}/{eth_month:02d}/{eth_year:04d}",
                "full_string_amharic": f"{eth_day} {EthiopianDateConverter.get_ethiopian_month_name(eth_month, True)} {eth_year}",
                "full_string_english": f"{eth_day} {EthiopianDateConverter.get_ethiopian_month_name(eth_month, False)} {eth_year}",
            }
        except Exception as e:
            logger.error(f"Error getting Ethiopian date parts: {e}")
            return {
                "year": 0,
                "month": 0,
                "day": 0,
                "month_name_amharic": "N/A",
                "month_name_english": "N/A",
                "is_leap_year": False,
                "days_in_year": 0,
                "string_format": "N/A",
                "full_string_amharic": "N/A",
                "full_string_english": "N/A",
            }

    @staticmethod
    def validate_ethiopian_date(year: int, month: int, day: int) -> Tuple[bool, str]:
        """
        Validate Ethiopian date parameters.

        Args:
            year: Ethiopian year
            month: Ethiopian month (1-13)
            day: Ethiopian day

        Returns:
            Tuple of (is_valid: bool, error_message: str)
        """
        try:
            if year < 1:
                return False, "Ethiopian year must be positive"

            if not (1 <= month <= 13):
                return False, "Ethiopian month must be between 1-13"

            month_lengths = (
                EthiopianDateConverter.LEAP_MONTH_LENGTHS
                if EthiopianDateConverter.is_ethiopian_leap_year(year)
                else EthiopianDateConverter.MONTH_LENGTHS
            )

            if not (1 <= day <= month_lengths[month - 1]):
                return (
                    False,
                    f"Day must be between 1-{month_lengths[month - 1]} for month {month}",
                )

            return True, "Valid Ethiopian date"

        except Exception as e:
            return False, f"Validation error: {e}"

    @staticmethod
    def get_ethiopian_year_range(gregorian_year: int) -> Tuple[int, int]:
        """
        Get the Ethiopian years that correspond to a Gregorian year.

        Since Ethiopian New Year is in September, each Gregorian year spans
        parts of two Ethiopian years.

        Args:
            gregorian_year: Gregorian year

        Returns:
            Tuple of (starting_ethiopian_year, ending_ethiopian_year)
        """
        # Ethiopian years that appear in this Gregorian year
        start_eth_year = gregorian_year - 8
        end_eth_year = gregorian_year - 7

        return start_eth_year, end_eth_year

    @staticmethod
    def get_ethiopian_new_year(ethiopian_year: int) -> datetime:
        """
        Get the Gregorian date for Ethiopian New Year.

        Args:
            ethiopian_year: Ethiopian year

        Returns:
            Gregorian date of Ethiopian New Year
        """
        greg_year = ethiopian_year + 7
        new_year_day = 11
        if EthiopianDateConverter.is_gregorian_leap_year(greg_year):
            new_year_day = 12

        return datetime(greg_year, 9, new_year_day)


# Test functions to verify conversion accuracy
def test_ethiopian_converter():
    """
    Test the Ethiopian date converter with known conversion examples.
    """
    test_cases = [
        # (Gregorian date, Expected Ethiopian date)
        ("2024-01-15", (2016, 10, 7)),  # Known conversion
        ("2024-09-11", (2017, 1, 1)),  # Ethiopian New Year
        ("2023-09-11", (2016, 1, 1)),  # Ethiopian New Year
        ("2024-12-31", (2017, 4, 22)),  # End of year
    ]

    print("Testing Ethiopian Date Converter:")
    print("-" * 50)

    for gregorian_str, expected_ethiopian in test_cases:
        try:
            result = EthiopianDateConverter.gregorian_to_ethiopian(gregorian_str)
            status = "✓ PASS" if result == expected_ethiopian else "✗ FAIL"
            print(
                f"{status} {gregorian_str} -> {result} (expected {expected_ethiopian})"
            )
        except Exception as e:
            print(f"✗ ERROR {gregorian_str} -> {e}")


if __name__ == "__main__":
    # Run tests if module is executed directly
    test_ethiopian_converter()

    # Show current date conversion
    print("\nCurrent Date Conversion:")
    print(f"Gregorian: {datetime.now().strftime('%Y-%m-%d')}")
    print(f"Ethiopian: {EthiopianDateConverter.get_current_ethiopian_date()}")

    # Show detailed current Ethiopian date
    details = EthiopianDateConverter.get_ethiopian_date_parts()
    print(f"\nDetailed Ethiopian Date:")
    print(f"Amharic: {details['full_string_amharic']}")
    print(f"English: {details['full_string_english']}")
    print(f"Leap Year: {details['is_leap_year']}")
